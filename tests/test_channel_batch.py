import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from channel_batch import (
    build_summary,
    classify_for_transcript,
    parse_channel_page,
    parse_relative_age_days,
    resolve_channel_page,
    run_batch,
    run_transcript_batch,
)

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
V1, V2, V3 = "AAAAAAAAAAA", "BBBBBBBBBBB", "CCCCCCCCCCC"


def _lockup(vid, title, views, age):
    return {"lockupViewModel": {
        "contentId": vid,
        "metadata": {"lockupMetadataViewModel": {
            "title": {"content": title},
            "metadataRows": [{"metadataParts": [
                {"text": {"content": views}}, {"text": {"content": age}},
            ]}],
        }},
    }}


def _channel_html():
    data = {"contents": [
        _lockup(V1, "Como sobreviver 10 dias?", "100K views", "2 days ago"),
        _lockup(V2, "Vídeo antigo de 40 dias", "10K views", "40 days ago"),
        _lockup(V3, "Novo estudo revelado", "5K views", "3 days ago"),
        _lockup(V1, "Duplicado deve sair", "1K views", "2 days ago"),
    ]}
    return "<script>var ytInitialData = " + json.dumps(data) + ";</script>"


def _dossier(vid, published_iso, title="Como sobreviver 10 dias?"):
    return {
        "schema_version": "gci-012-youtube-dossier/1",
        "video_id": vid,
        "source_url": f"https://www.youtube.com/watch?v={vid}",
        "metadata": {
            "title_original": title, "channel_name": "Canal Teste",
            "published_at": published_iso, "duration_sec": 600,
            "view_count": 1000, "like_count": "não obtido",
        },
        "packaging": {
            "title": title, "title_length_chars": len(title),
            "title_has_question": "?" in title, "title_has_number": any(c.isdigit() for c in title),
            "thumbnail": {"status": "observado", "dimensions": [480, 360]},
            "chapters_count": 2,
            "chapters": [{"start_sec": 0, "label": "Abertura"}, {"start_sec": 60, "label": "Prova"}],
        },
        "transcript": {"status": "não obtido", "cue_count": None, "first_cues_sec": [], "last_cues_sec": []},
        "description_signals": {
            "present": True, "cta_subscribe_term": "inscreva-se",
            "sponsorship_terms": [], "affiliate_terms": [], "external_link_count": 1,
        },
        "comments": {"status": "não obtido", "count": "não obtido",
                     "loaded_rows": "não obtido", "readable_rows": "não obtido",
                     "text_signals": "não obtido"},
        "frames": {"status": "não obtido", "screenshots": [], "motion": "não obtido"},
        "narrative": {"chapters": [], "speech_cues": [], "motion_status": "não obtido", "audio_status": "não obtido"},
        "collection_errors": [],
        "limitations": [],
    }


def _fake_collect(vid):
    published = {
        V1: (NOW - timedelta(days=2)).isoformat().replace("+00:00", "Z"),
        V2: (NOW - timedelta(days=40)).isoformat().replace("+00:00", "Z"),
        V3: (NOW - timedelta(days=3)).isoformat().replace("+00:00", "Z"),
    }[vid]
    titles = {V1: "Como sobreviver 10 dias?", V2: "Antigo", V3: "Novo estudo revelado"}
    return _dossier(vid, published, titles[vid])


def _fake_browser(vid, frames_dir, duration):
    Path(frames_dir).mkdir(parents=True, exist_ok=True)
    return {
        "likes_count": 42, "comments_count": 9, "comments_loaded_rows": 20,
        "comments_readable_rows": 20, "transcript_rows": 12,
        "cue_first_sec": [0, 5], "cue_last_sec": [590], "cue_missing_timestamps": 0,
        "screenshots": [{"anchor_sec": 2, "observed_sec": 2.1, "file": f"{vid}-2.jpg"}],
        "errors": [],
    }


class TestDiscovery(unittest.TestCase):
    def test_resolve_and_parse(self):
        self.assertEqual(
            resolve_channel_page("@Arquivo_Jurássico"),
            "https://www.youtube.com/@Arquivo_Jur%C3%A1ssico/videos",
        )
        self.assertTrue(resolve_channel_page("https://www.youtube.com/@foo").endswith("/videos"))
        with self.assertRaises(ValueError):
            resolve_channel_page("https://www.youtube.com/watch?v=AAAAAAAAAAA")
        items = parse_channel_page(_channel_html(), "https://www.youtube.com/@x/videos")
        self.assertEqual([i["video_id"] for i in items], [V1, V2, V3])  # dedupe mantém o primeiro
        self.assertEqual(items[0]["published_text"], "2 days ago")
        self.assertEqual(items[0]["views_text"], "100K views")

    def test_relative_age_multilingue(self):
        self.assertEqual(parse_relative_age_days("2 days ago"), 2.0)
        self.assertEqual(parse_relative_age_days("há 3 dias"), 3.0)
        self.assertEqual(parse_relative_age_days("hace 2 semanas"), 14.0)
        self.assertEqual(parse_relative_age_days("vor 2 Wochen"), 14.0)
        self.assertIsNone(parse_relative_age_days("transmitido hoje"))


class TestRunBatch(unittest.TestCase):
    def test_window_browser_budget_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            summary = run_batch(
                ["@canalteste"], out, days=30, max_videos_per_channel=10,
                browser_limit=1, fetch_channel_html=lambda url: _channel_html(),
                collect_video=_fake_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            by_slug = summary["channels"][0]
            self.assertEqual(by_slug["status"], "concluído")
            self.assertEqual(by_slug["discovered_count"], 3)
            self.assertEqual(by_slug["eligible_written"], 2)  # V2 fora da janela
            self.assertEqual(by_slug["examined_count"], 3)
            self.assertEqual(by_slug["remaining_not_examined"], 0)
            self.assertFalse(by_slug["truncation"]["capped"])
            statuses = {e["video_id"]: e["status"] for e in by_slug["videos"]}
            self.assertEqual(statuses[V1], "written")
            self.assertEqual(statuses[V3], "written")
            self.assertTrue(statuses[V2].startswith("excluded"))
            self.assertTrue((out / "canalteste" / f"{V1}.json").is_file())
            self.assertTrue((out / "canalteste" / f"{V1}.md").is_file())
            self.assertTrue((out / "progress.json").is_file())
            first = json.loads((out / "canalteste" / f"{V1}.json").read_text())
            second = json.loads((out / "canalteste" / f"{V3}.json").read_text())
            self.assertEqual(first["transcript"]["status"], "observado")   # gastou o budget
            self.assertEqual(second["transcript"]["status"], "não obtido")  # budget esgotado
            self.assertEqual(summary["aggregate"]["videos_analyzed"], 2)
            self.assertEqual(summary["aggregate"]["with_cta_subscribe"], 2)

            calls = []
            def exploding_collect(vid):
                calls.append(vid)
                raise AssertionError("não deve reprocessar dossiê existente")
            resumed = run_batch(
                ["@canalteste"], out, days=30, max_videos_per_channel=10,
                browser_limit=1, fetch_channel_html=lambda url: _channel_html(),
                collect_video=exploding_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            self.assertEqual(calls, [])
            statuses2 = {e["video_id"]: e["status"] for e in resumed["channels"][0]["videos"]}
            self.assertEqual(statuses2[V1], "exists_resumed")

    def test_cap_truncation_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            summary = run_batch(
                ["@canalteste"], out, days=30, max_videos_per_channel=1,
                no_browser=True, fetch_channel_html=lambda url: _channel_html(),
                collect_video=_fake_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            index = summary["channels"][0]
            self.assertEqual(index["discovered_count"], 3)
            self.assertEqual(index["examined_count"], 1)
            self.assertEqual(index["remaining_not_examined"], 2)
            self.assertTrue(index["truncation"]["capped"])
            self.assertEqual(summary["aggregate"]["channels_capped"], 1)
            self.assertEqual(summary["aggregate"]["remaining_not_examined_total"], 2)
            self.assertIn("Restantes não examinados", (out / "summary.md").read_text())

    def test_inaccessible_channel_continues(self):
        def fetch(url):
            if "bad" in url:
                raise OSError("offline")
            return _channel_html()
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_batch(
                ["@bad", "@good"], Path(tmp) / "out", days=30, max_videos_per_channel=1,
                no_browser=True, fetch_channel_html=fetch,
                collect_video=_fake_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            self.assertEqual(summary["channels"][0]["status"], "inacessível")
            self.assertEqual(summary["channels"][1]["status"], "concluído")

    def test_summary_signals_traceable(self):
        summary = build_summary([{"channel_slug": "canalteste", "dossier": _dossier(V1, NOW.isoformat())}])
        video = summary["videos"][0]
        self.assertEqual(video["source_url"], f"https://www.youtube.com/watch?v={V1}")
        self.assertTrue(video["signals"]["hooks"]["title_has_question"])
        self.assertEqual(video["signals"]["cta_sponsorship"]["cta_subscribe_term"], "inscreva-se")
        self.assertIn("sobreviver", video["signals"]["themes"]["terms"])
        self.assertEqual(video["signals"]["comments"]["text_signals"], "não obtido")


def _transcript_html():
    data = {"contents": [
        _lockup(V2, "Carro elétrico pela metade do preço", "10K views", "3 days ago"),
        _lockup(V1, "Como vender com IA no WhatsApp", "20K views", "2 days ago"),
        _lockup(V3, "Agente de IA para vender para clientes", "30K views", "4 days ago"),
    ]}
    return "<script>var ytInitialData = " + json.dumps(data) + ";</script>"


def _transcript_metadata(vid):
    published = {
        V1: (NOW - timedelta(days=2)).isoformat().replace("+00:00", "Z"),
        V2: (NOW - timedelta(days=3)).isoformat().replace("+00:00", "Z"),
        V3: (NOW - timedelta(days=4)).isoformat().replace("+00:00", "Z"),
    }[vid]
    base = {"published_at": published, "duration_sec": 900}
    if vid == V1:
        return {**base, "title": "Como vender com IA no WhatsApp",
                "description": "agente de IA atende clientes no WhatsApp, agenda horários e vende online"}
    if vid == V3:
        return {**base, "title": "Agente de IA para vender para clientes",
                "description": "automatiza vendas e atendimento para clientes com IA"}
    return {**base, "title": "Carro elétrico pela metade do preço",
            "description": "planilha financeira e redes sociais"}


def _transcript_browser(vid, frames_dir):
    if vid == V1:
        return {"cues": [{"start_sec": 0.0, "text": "oi"}, {"start_sec": 65.0, "text": "venda"}], "errors": []}
    return {"cues": [], "errors": [], "transcript_rows": 0, "transcript_absent_confirmed": True}


class TestTranscriptBatch(unittest.TestCase):
    def test_classify_include_exclude_conditional(self):
        self.assertEqual(classify_for_transcript(
            "Como vender com IA no WhatsApp",
            "agente de IA atende clientes e vende online")[0], "incluir")
        self.assertEqual(classify_for_transcript(
            "Carro elétrico pela metade do preço", "planilha financeira")[0], "excluir")
        self.assertEqual(classify_for_transcript(
            "Como ganhar dinheiro com IA", "aprenda novas formas de renda online")[0], "condicional")

    def test_batch_writes_only_txt_and_resumes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            receipt = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=_transcript_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V2], "excluido")
            self.assertEqual(statuses[V1], "transcrito")
            self.assertEqual(statuses[V3], "sem_transcricao")
            self.assertEqual(receipt["aggregate"]["transcrito"], 1)
            self.assertEqual(receipt["aggregate"]["sem_transcricao"], 1)
            txt = out / "canalteste" / f"{V1}.txt"
            self.assertTrue(txt.is_file())
            self.assertIn("[00:00] oi", txt.read_text(encoding="utf-8"))
            self.assertIn("[01:05] venda", txt.read_text(encoding="utf-8"))
            self.assertFalse((out / "canalteste" / "frames").exists())
            written = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
            self.assertEqual(written, ["canalteste/" + V1 + ".txt", "progress.json", "receipt.json"])

            def exploding_metadata(vid):
                raise AssertionError("retomada não deve rebuscar metadados de estados terminais")

            def exploding_browser(vid, frames_dir):
                raise AssertionError("retomada não deve retranscrever concluídos")

            resumed = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=exploding_metadata,
                run_browser_captions=exploding_browser, now=NOW,
            )
            statuses2 = {v["video_id"]: v["status"] for v in resumed["channels"][0]["videos"]}
            self.assertEqual(statuses2[V1], "exists_resumed")
            self.assertEqual(statuses2[V3], "sem_transcricao")
            self.assertEqual(statuses2[V2], "excluido")


    def test_resume_retranscribes_when_txt_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            kwargs = dict(
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata, now=NOW,
            )
            run_transcript_batch(["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                                 run_browser_captions=_transcript_browser, **kwargs)
            (out / "canalteste" / f"{V1}.txt").unlink()
            calls = []
            def counting_browser(vid, frames_dir):
                calls.append(vid)
                return _transcript_browser(vid, frames_dir)
            resumed = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                run_browser_captions=counting_browser, **kwargs,
            )
            statuses = {v["video_id"]: v["status"] for v in resumed["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "transcrito")  # não exists_resumed sem .txt íntegro
            self.assertIn(V1, calls)
            self.assertTrue((out / "canalteste" / f"{V1}.txt").is_file())
            # Janela atual menor exclui mesmo com checkpoint anterior transcrito.
            calls.clear()
            shrunk = run_transcript_batch(
                ["@canalteste"], out, days=1, max_transcripts_per_channel=3,
                run_browser_captions=counting_browser, **kwargs,
            )
            statuses3 = {v["video_id"]: v["status"] for v in shrunk["channels"][0]["videos"]}
            self.assertEqual(statuses3[V1], "excluido")
            self.assertEqual(calls, [])

    def test_operational_failure_is_recoverable_not_sem_transcricao(self):
        def node_missing_browser(vid, frames_dir):
            return {"cues": [], "errors": ["Node.js não encontrado para o coletor de navegador"]}
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=node_missing_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "erro_recuperavel")
            self.assertEqual(statuses[V3], "erro_recuperavel")

    def test_malformed_cue_filtered_and_batch_continues(self):
        def malformed_browser(vid, frames_dir):
            if vid == V1:
                return {"cues": [{"start_sec": 0.0, "text": "ok"}, {"start_sec": 5.0}], "errors": []}
            return _transcript_browser(vid, frames_dir)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            receipt = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=malformed_browser, now=NOW,
            )
            by_id = {v["video_id"]: v for v in receipt["channels"][0]["videos"]}
            self.assertEqual(by_id[V1]["status"], "transcrito")
            self.assertEqual(by_id[V1]["cues"], 1)
            self.assertEqual(by_id[V3]["status"], "sem_transcricao")  # vídeo seguinte processado
            self.assertFalse((out / "canalteste" / f"{V1}.txt.tmp").exists())


    def test_resume_hash_tamper_and_window_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            kwargs = dict(
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata, now=NOW,
            )
            run_transcript_batch(["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                                 run_browser_captions=_transcript_browser, **kwargs)
            txt = out / "canalteste" / f"{V1}.txt"
            tampered = txt.read_text(encoding="utf-8").replace("oi", "xx")
            self.assertEqual(len(tampered.splitlines()), 2)  # mesmo nº de linhas
            txt.write_text(tampered, encoding="utf-8")
            calls = []
            def counting_browser(vid, frames_dir):
                calls.append(vid)
                return _transcript_browser(vid, frames_dir)
            rerun = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                run_browser_captions=counting_browser, **kwargs,
            )
            statuses = {v["video_id"]: v["status"] for v in rerun["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "transcrito")  # hash diverge ⇒ retranscreve
            self.assertIn(V1, calls)
            self.assertIn("oi", txt.read_text(encoding="utf-8"))
            # 90 -> 1 -> 90: excluído pela janela curta volta a transcrito retomado.
            shrunk = run_transcript_batch(
                ["@canalteste"], out, days=1, max_transcripts_per_channel=3,
                run_browser_captions=counting_browser, **kwargs,
            )
            statuses2 = {v["video_id"]: v["status"] for v in shrunk["channels"][0]["videos"]}
            self.assertEqual(statuses2[V1], "excluido")
            calls.clear()
            back = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                run_browser_captions=counting_browser, **kwargs,
            )
            statuses3 = {v["video_id"]: v["status"] for v in back["channels"][0]["videos"]}
            self.assertEqual(statuses3[V1], "exists_resumed")
            self.assertNotIn(V1, calls)

    def test_empty_panel_without_explicit_absence_is_recoverable(self):
        def empty_panel_browser(vid, frames_dir):
            return {"cues": [], "errors": []}  # sem transcript_rows: sem evidência explícita
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=empty_panel_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "erro_recuperavel")
            self.assertEqual(statuses[V3], "erro_recuperavel")

    def test_invalid_and_nonlist_cues_scoped_recoverable(self):
        def weird_browser(vid, frames_dir):
            if vid == V1:
                return {"cues": [{"start_sec": "x", "text": 123}], "errors": []}
            return {"cues": "não-é-lista", "errors": []}
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=weird_browser, now=NOW,
            )
            by_id = {v["video_id"]: v for v in receipt["channels"][0]["videos"]}
            self.assertEqual(by_id[V1]["status"], "erro_recuperavel")
            self.assertIn("nenhum item válido", by_id[V1]["reason"])
            self.assertEqual(by_id[V3]["status"], "erro_recuperavel")  # lote continuou após V1
            self.assertIn("formato inesperado", by_id[V3]["reason"])


    def test_legacy_checkpoint_without_hash_reprocesses_and_records_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            kwargs = dict(fetch_channel_html=lambda url: _transcript_html(),
                          fetch_metadata=_transcript_metadata, now=NOW)
            run_transcript_batch(["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                                 run_browser_captions=_transcript_browser, **kwargs)
            progress = json.loads((out / "progress.json").read_text(encoding="utf-8"))
            entry = progress["channels"]["canalteste"]["videos"][V1]
            self.assertTrue(entry.get("sha256"))
            del entry["sha256"]  # checkpoint legado sem digest verificável
            (out / "progress.json").write_text(json.dumps(progress), encoding="utf-8")
            txt = out / "canalteste" / f"{V1}.txt"
            txt.write_text(txt.read_text(encoding="utf-8").replace("oi", "xx"), encoding="utf-8")
            calls = []
            def counting_browser(vid, frames_dir):
                calls.append(vid)
                return _transcript_browser(vid, frames_dir)
            rerun = run_transcript_batch(["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                                         run_browser_captions=counting_browser, **kwargs)
            statuses = {v["video_id"]: v["status"] for v in rerun["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "transcrito")  # reprocessa uma vez, não aceita legado
            self.assertIn(V1, calls)
            self.assertIn("oi", txt.read_text(encoding="utf-8"))
            entry2 = json.loads((out / "progress.json").read_text(encoding="utf-8"))["channels"]["canalteste"]["videos"][V1]
            self.assertTrue(entry2.get("sha256"))

    def test_unknown_date_exclusion_reevaluated_on_window_expansion(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            meta_calls = []
            def counting_metadata(vid):
                meta_calls.append(vid)
                return _transcript_metadata(vid)
            kwargs = dict(fetch_channel_html=lambda url: _transcript_html(),
                          fetch_metadata=counting_metadata, now=NOW, run_browser_captions=_transcript_browser)
            first = run_transcript_batch(["@canalteste"], out, days=1, max_transcripts_per_channel=3, **kwargs)
            first_by_id = {v["video_id"]: v for v in first["channels"][0]["videos"]}
            self.assertEqual(first_by_id[V2]["status"], "excluido")  # idade relativa, sem data exata
            meta_calls.clear()
            second = run_transcript_batch(["@canalteste"], out, days=90, max_transcripts_per_channel=3, **kwargs)
            second_by_id = {v["video_id"]: v for v in second["channels"][0]["videos"]}
            self.assertIn(V2, meta_calls)  # reavaliado na janela atual, não reusado
            self.assertIn("sem aplicação comercial", second_by_id[V2]["reason"])

    def test_rows_zero_without_absent_flag_is_recoverable(self):
        def unconfirmed_browser(vid, frames_dir):
            return {"cues": [], "errors": [], "transcript_rows": 0}
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=unconfirmed_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "erro_recuperavel")
            self.assertEqual(statuses[V3], "erro_recuperavel")

    def test_nan_inf_cues_filtered_batch_continues(self):
        def nan_browser(vid, frames_dir):
            if vid == V1:
                return {"cues": [
                    {"start_sec": float("nan"), "text": "bad"},
                    {"start_sec": float("inf"), "text": "bad2"},
                    {"start_sec": 0.0, "text": "ok"},
                ], "errors": []}
            return _transcript_browser(vid, frames_dir)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            receipt = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=nan_browser, now=NOW,
            )
            by_id = {v["video_id"]: v for v in receipt["channels"][0]["videos"]}
            self.assertEqual(by_id[V1]["status"], "transcrito")
            self.assertEqual(by_id[V1]["cues"], 1)
            self.assertEqual(by_id[V3]["status"], "sem_transcricao")  # canal/lote continua
            self.assertEqual((out / "canalteste" / f"{V1}.txt").read_text(encoding="utf-8"), "[00:00] ok\n")


    def test_unconfirmed_absent_flag_false_is_recoverable(self):
        def unconfirmed_browser(vid, frames_dir):
            # Painel pode ter sido clicado sem abrir: rows=0 sem confirmação explícita.
            return {"cues": [], "errors": [], "transcript_rows": 0, "transcript_absent_confirmed": False}
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=unconfirmed_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "erro_recuperavel")
            self.assertEqual(statuses[V3], "erro_recuperavel")

    def test_huge_int_timestamp_filtered_batch_continues(self):
        def huge_browser(vid, frames_dir):
            if vid == V1:
                return {"cues": [
                    {"start_sec": 10**400, "text": "fora de alcance"},
                    {"start_sec": 0.0, "text": "ok"},
                ], "errors": []}
            return _transcript_browser(vid, frames_dir)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            receipt = run_transcript_batch(
                ["@canalteste"], out, days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=huge_browser, now=NOW,
            )
            by_id = {v["video_id"]: v for v in receipt["channels"][0]["videos"]}
            self.assertEqual(by_id[V1]["status"], "transcrito")
            self.assertEqual(by_id[V1]["cues"], 1)
            self.assertEqual(by_id[V3]["status"], "sem_transcricao")  # lote continua após V1
            self.assertEqual((out / "canalteste" / f"{V1}.txt").read_text(encoding="utf-8"), "[00:00] ok\n")


    def test_hidden_panel_zero_rows_is_recoverable(self):
        def hidden_panel_browser(vid, frames_dir):
            # Painel montado mas oculto/não aberto: produtor não confirma ausência.
            return {"cues": [], "errors": [], "transcript_rows": 0,
                    "transcript_absent_confirmed": False, "panelOpen": False}
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=hidden_panel_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "erro_recuperavel")
            self.assertEqual(statuses[V3], "erro_recuperavel")


    def test_panel_self_aria_busy_is_recoverable_and_collector_checks_self(self):
        # Produtor: o coletor deve olhar o aria-busy do próprio painel, não só descendentes.
        source = (Path(__file__).resolve().parents[1] / "youtube_dossier" / "browser.mjs").read_text(encoding="utf-8")
        self.assertIn("panel.getAttribute('aria-busy')", source)
        # Consumidor: sem confirmação explícita, painel ocupado é erro_recuperavel (nunca terminal).
        def busy_panel_browser(vid, frames_dir):
            return {"cues": [], "errors": [], "transcript_rows": 0,
                    "transcript_absent_confirmed": False, "panelOpen": False}
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_transcript_batch(
                ["@canalteste"], Path(tmp) / "out", days=90, max_transcripts_per_channel=3,
                fetch_channel_html=lambda url: _transcript_html(),
                fetch_metadata=_transcript_metadata,
                run_browser_captions=busy_panel_browser, now=NOW,
            )
            statuses = {v["video_id"]: v["status"] for v in receipt["channels"][0]["videos"]}
            self.assertEqual(statuses[V1], "erro_recuperavel")
            self.assertEqual(statuses[V3], "erro_recuperavel")


if __name__ == "__main__":
    unittest.main()
