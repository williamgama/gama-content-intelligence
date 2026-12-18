"""Testes stdlib (unittest) para timeline_interchange / GCI-011 frente C.

Rodar a partir da raiz do repo:
    python3 -m unittest tests.test_timeline_interchange -v
Nenhum teste toca projetos reais do usuario; tudo ocorre em sandbox temporario.
"""

import copy
import json
import plistlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from timeline_interchange import (  # noqa: E402
    apply_correction_with_diff,
    build_synthetic_timeline,
    compute_sha256,
    detect_capcut,
    export_edl,
    parse_edl,
    read_timeline,
    relink_timeline,
    rollback_to_version,
    save_version,
    validate_timeline,
    write_timeline,
)


def _strip_checksum(data):
    return {k: v for k, v in data.items() if k != "checksum"}


def _all_media_hashes(timeline):
    hashes = {}
    for scene in timeline["scenes"]:
        hashes[(scene["id"], "media")] = scene["media"]["sha256"]
        if scene.get("audio"):
            hashes[(scene["id"], "audio")] = scene["audio"]["sha256"]
    return hashes


class TimelineInterchangeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name) / "sandbox"
        self.base.mkdir(parents=True)
        self.timeline = build_synthetic_timeline(self.base)
        self.file_hashes_before = {
            p.name: compute_sha256(p) for p in sorted((self.base / "media").iterdir())
        }

    def test_synthetic_timeline_is_valid_and_hashes_match_files(self):
        self.assertEqual([], validate_timeline(self.timeline, media_root=self.base))
        for scene in self.timeline["scenes"]:
            self.assertEqual(scene["source"]["license"], "CC0-1.0-sintetico-GCI-011")
            self.assertEqual(
                scene["media"]["sha256"],
                compute_sha256(self.base / scene["media"]["ref"]),
            )
            self.assertIn("text", scene["caption"])
            self.assertIn("sha256", scene["audio"])

    def test_json_round_trip_and_reimport_after_manual_edit(self):
        path = self.base / "timeline.json"
        written = write_timeline(self.timeline, path)
        reread = read_timeline(path)
        self.assertEqual(written, reread)
        self.assertEqual([], validate_timeline(reread, media_root=self.base))

        # Reimportacao JSON pos-edicao manual/sintetica do arquivo.
        edited = json.loads(path.read_text(encoding="utf-8"))
        edited.pop("checksum", None)
        edited["scenes"][0]["caption"]["text"] = "Legenda editada manualmente"
        reparsed = write_timeline(edited, path)
        self.assertEqual("Legenda editada manualmente", reparsed["scenes"][0]["caption"]["text"])
        self.assertEqual([], validate_timeline(read_timeline(path), media_root=self.base))

    def test_validator_rejects_tampering(self):
        bad = copy.deepcopy(self.timeline)
        bad["scenes"][0]["media"]["sha256"] = "0" * 64
        errors = validate_timeline(bad, media_root=self.base)
        self.assertTrue(any("hash" in e for e in errors), errors)

        bad2 = copy.deepcopy(self.timeline)
        bad2["scenes"][1]["pts_in"] = 99.0
        self.assertTrue(validate_timeline(bad2))

        bad3 = copy.deepcopy(self.timeline)
        del bad3["scenes"][0]["source"]["license"]
        self.assertTrue(any("license" in e for e in validate_timeline(bad3)))

    def test_edl_export_is_readable_and_parse_round_trips(self):
        edl = export_edl(self.timeline)
        self.assertIn("TITLE: GCI-011 synthetic timeline", edl)
        self.assertIn("001", edl)
        self.assertIn("00:00:02:15", edl)  # 2.5s a 30fps
        self.assertIn("take-a.bin", edl)
        parsed = parse_edl(edl)
        self.assertEqual(_strip_checksum(self.timeline), parsed)
        self.assertEqual([], validate_timeline(parsed, media_root=self.base))

    def test_relink_after_moving_copy_of_media_folder_hashes_unchanged(self):
        original_path = self.base / "timeline.json"
        written = write_timeline(self.timeline, original_path)

        moved_root = Path(self._tmp.name) / "moved"
        relocated = moved_root / "relocated-media"
        shutil.copytree(self.base / "media", relocated)

        relinked, report = relink_timeline(written, search_root=moved_root, timeline_dir=moved_root)
        self.assertTrue(report)
        self.assertTrue(all(r["status"] in ("relinked", "already_ok") for r in report), report)
        self.assertTrue(any(r["status"] == "relinked" for r in report), report)
        for scene in relinked["scenes"]:
            self.assertTrue(scene["media"]["ref"].startswith("relocated-media/"), scene["media"]["ref"])

        # Hashes de conteudo inalterados (original e copia).
        self.assertEqual(_all_media_hashes(written), _all_media_hashes(relinked))
        self.assertEqual(
            self.file_hashes_before,
            {p.name: compute_sha256(p) for p in sorted((self.base / "media").iterdir())},
        )
        self.assertEqual(
            self.file_hashes_before,
            {p.name: compute_sha256(p) for p in sorted(relocated.iterdir())},
        )

        new_path = moved_root / "timeline.json"
        write_timeline(relinked, new_path)
        self.assertEqual([], validate_timeline(read_timeline(new_path), media_root=moved_root))

    def test_correction_diff_applied_and_rollback_by_version(self):
        versions = self.base / "versions"
        v1_path = save_version(self.timeline, versions, "v1")
        v1 = read_timeline(v1_path)
        untouched_before = _all_media_hashes(v1)

        corrected, diff = apply_correction_with_diff(
            v1,
            "scene-002",
            new_media_ref="media/take-c.bin",
            source_in=1.5,
            source_out=3.5,
            caption_text="Meio sintetico corrigido",
            media_root=self.base,
        )
        # Diff estruturado contem troca de take, trim e legenda.
        paths = {d["path"] for d in diff}
        self.assertIn("scenes[scene-002].media.ref", paths)
        self.assertIn("scenes[scene-002].media.sha256", paths)
        self.assertIn("scenes[scene-002].source_in", paths)
        self.assertIn("scenes[scene-002].source_out", paths)
        self.assertIn("scenes[scene-002].caption.text", paths)
        scene2 = next(s for s in corrected["scenes"] if s["id"] == "scene-002")
        self.assertEqual("media/take-c.bin", scene2["media"]["ref"])
        self.assertEqual(
            compute_sha256(self.base / "media/take-c.bin"), scene2["media"]["sha256"]
        )
        self.assertEqual([], validate_timeline(corrected, media_root=self.base))

        # Hashes das cenas nao tocadas permanecem iguais.
        after = _all_media_hashes(corrected)
        for key, value in untouched_before.items():
            if key != ("scene-002", "media"):
                self.assertEqual(value, after[key], key)

        save_version(corrected, versions, "v2")
        restored_path = self.base / "restored.json"
        restored = rollback_to_version(versions, "v1", restored_path)
        self.assertEqual(v1, restored)
        self.assertEqual(v1, read_timeline(restored_path))

    def test_detect_capcut_synthetic_plist_is_sanitized(self):
        app = Path(self._tmp.name) / "CapCut.app" / "Contents"
        app.mkdir(parents=True)
        with (app / "Info.plist").open("wb") as handle:
            plistlib.dump(
                {
                    "CFBundleDisplayName": "CapCut",
                    "CFBundleShortVersionString": "9.5.0",
                    "CFBundleVersion": "9.5.0",
                    "CFBundleIdentifier": "com.example.synthetic",
                },
                handle,
            )
        projects = Path(self._tmp.name) / "projects"
        (projects / "secret-project-name-alpha").mkdir(parents=True)
        (projects / "secret-project-name-beta").mkdir(parents=True)
        result = detect_capcut(info_plist=app / "Info.plist", projects_dir=projects)
        self.assertTrue(result["detected"])
        self.assertEqual("9.5.0", result["version"])
        self.assertEqual(2, result["project_entry_count"])
        self.assertNotIn("secret", str(result))
        self.assertNotIn(str(self._tmp.name), str(result))


if __name__ == "__main__":
    unittest.main(verbosity=2)
