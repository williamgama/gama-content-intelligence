"""Nucleo original (stdlib) de outlier por idade comparavel — GCI-011 frente A.

Implementacao propria, inspirada no protocolo do repositorio (assistant
metodologia), sem copiar codigo de terceiros. Contrato principal:

- snapshots datados com video_id/channel_id, published/observed UTC;
- dedupe explicito por (video_id, observed_at_utc) com politica declarada;
- cohortes D7/D30/D90 com tolerancia declarada, focal fora da baseline;
- mediana robusta + IQR + n; minimos own>=10 / peers>=20,>=5 canais,<=25%;
- views/duracao-idade ("lifetime") separado de velocidade observada;
- views_per_subscriber como criterio registrado (GCI-028/Notion): proxy
  views/inscritos do snapshot focal, sem inferir a origem das views;
  abaixo do piso nao classifica outlier mesmo com razao vs mediana alta;
  denominador ausente/zero ou subconjunto com inscritos fora das travas
  (tamanho/diversidade/concentracao) => classification=insufficient_data e a
  razao vs mediana fica apenas como diagnostico separado
  (median_ratio_diagnostic), nunca como classificacao combinada;
- zero/ausente => null, nunca fallback numerico;
- controles P40-60 e <=P25 quando ha coorte;
- JSON com classification/confidence/reasons[].
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from statistics import median

SCHEMA_VERSION = "gci-outlier/1"
TARGET_AGES_DAYS = (7, 30, 90)
DEFAULT_TOLERANCES_DAYS = {7: 1.0, 30: 3.0, 90: 7.0}
DEDUPE_POLICIES = ("keep_first", "keep_last", "reject_duplicates")
SCOPES = ("own_channel", "peers")
COUNT_FIELDS = ("views", "likes", "comments", "subscribers")
# Procedencias de idioma que nao sustentam comparacao falada.
WEAK_LANGUAGE_PROVENANCE = {"", "unknown", "title_only", "titulo"}


def parse_utc(value):
    """Parse ISO-8601 com fuso explicito; retorna datetime UTC ou None."""
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def _fmt_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm_count(value, field, issues):
    """Zero/ausente => None (nunca fallback). Negativo/bool/texto => None+issue."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        issues.append(f"invalid_{field}")
        return None
    if isinstance(value, float) and not value.is_integer():
        issues.append(f"invalid_{field}")
        return None
    ivalue = int(value)
    if ivalue < 0:
        issues.append(f"invalid_{field}")
        return None
    if ivalue == 0:
        issues.append(f"zero_{field}_converted_to_null")
        return None
    return ivalue


def _norm_duration(value, issues):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        issues.append("invalid_duration_sec")
        return None
    if value <= 0:
        issues.append("zero_duration_sec_converted_to_null")
        return None
    return float(value) if isinstance(value, float) else int(value)


def _primary_language(value):
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    return text.replace("_", "-").split("-")[0]


def normalize_snapshot(raw, index):
    """Retorna (snapshot|None, issues[]). None apenas se faltar chave estrutural."""
    issues = []
    if not isinstance(raw, dict):
        return None, ["snapshot_not_object"]
    video_id = raw.get("video_id")
    channel_id = raw.get("channel_id")
    published = parse_utc(raw.get("published_at_utc"))
    observed = parse_utc(raw.get("observed_at_utc"))
    if not isinstance(video_id, str) or not video_id.strip():
        issues.append("missing_video_id")
    if not isinstance(channel_id, str) or not channel_id.strip():
        issues.append("missing_channel_id")
    if raw.get("published_at_utc") is None:
        issues.append("missing_published_at_utc")
    elif published is None:
        issues.append("invalid_published_at_utc")
    if raw.get("observed_at_utc") is None:
        issues.append("missing_observed_at_utc")
    elif observed is None:
        issues.append("invalid_observed_at_utc")
    if issues:
        return None, issues

    snap = {
        "original_index": index,
        "video_id": video_id.strip(),
        "channel_id": channel_id.strip(),
        "published_at_utc": _fmt_utc(published),
        "observed_at_utc": _fmt_utc(observed),
        "duration_sec": _norm_duration(raw.get("duration_sec"), issues),
        "language": _primary_language(raw.get("language")),
        "language_original": (str(raw["language"]).strip().lower()
                              if raw.get("language") is not None else None),
        "language_provenance": (str(raw["language_provenance"]).strip().lower()
                                if raw.get("language_provenance") is not None else None),
        "format": (str(raw["format"]).strip().lower()
                   if raw.get("format") is not None else None),
        "niche": (str(raw["niche"]).strip().lower()
                  if raw.get("niche") is not None else None),
        "source_url": raw.get("source_url"),
        "source_kind": raw.get("source_kind"),
        "note": raw.get("note"),
        "normalization_issues": issues,
    }
    for field in COUNT_FIELDS:
        snap[field] = _norm_count(raw.get(field), field, issues)
    snap["normalization_issues"] = list(dict.fromkeys(issues))
    return snap, snap["normalization_issues"]


def dedupe_snapshots(snapshots, policy="keep_first"):
    """Dedupe por (video_id, observed_at_utc) com politica explicita."""
    if policy not in DEDUPE_POLICIES:
        raise ValueError(f"dedupe_policy invalida: {policy!r}")
    groups = {}
    for snap in snapshots:
        key = (snap["video_id"], snap["observed_at_utc"])
        groups.setdefault(key, []).append(snap)
    kept, duplicate_groups = [], []
    for (video_id, observed), group in groups.items():
        if len(group) == 1:
            kept.append(group[0])
            continue
        if policy == "keep_first":
            kept.append(group[0])
            kept_idx, rejected = group[0]["original_index"], group[1:]
        elif policy == "keep_last":
            kept.append(group[-1])
            kept_idx, rejected = group[-1]["original_index"], group[:-1]
        else:  # reject_duplicates: nenhuma copia do grupo duplicado fica
            kept_idx, rejected = None, group
        duplicate_groups.append({
            "video_id": video_id,
            "observed_at_utc": observed,
            "policy": policy,
            "kept_original_index": kept_idx,
            "rejected_original_indices": [s["original_index"] for s in rejected],
        })
    kept.sort(key=lambda s: s["original_index"])
    duplicate_groups.sort(key=lambda g: (g["video_id"], g["observed_at_utc"]))
    return kept, duplicate_groups


def percentile(values, p):
    """Percentil linear (tipo 7) sem dependencias externas."""
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (p / 100.0) * (len(ordered) - 1)
    lo = int(rank)
    hi = min(lo + 1, len(ordered) - 1)
    frac = rank - lo
    return float(ordered[lo] + frac * (ordered[hi] - ordered[lo]))


def percentile_rank(value, values):
    """100*(n_menor + 0.5*n_igual)/n — regra de empate da metodologia."""
    if value is None or not values:
        return None
    less = sum(1 for v in values if v < value)
    equal = sum(1 for v in values if v == value)
    return 100.0 * (less + 0.5 * equal) / len(values)


def _velocities_for_video(snaps):
    """Velocidades observadas entre snapshots validos consecutivos do video."""
    ordered = sorted(snaps, key=lambda s: s["observed_at_utc"])
    out = []
    for a, b in zip(ordered, ordered[1:]):
        delta_hours = (parse_utc(b["observed_at_utc"]) -
                       parse_utc(a["observed_at_utc"])).total_seconds() / 3600.0
        entry = {
            "from_observed_at_utc": a["observed_at_utc"],
            "to_observed_at_utc": b["observed_at_utc"],
            "delta_hours": delta_hours,
            "delta_views": None,
            "velocity_per_hour": None,
            "status": None,
        }
        if a["views"] is None or b["views"] is None:
            entry["status"] = "missing_views"
        elif delta_hours <= 0:
            entry["status"] = "non_positive_delta_hours"
            entry["delta_views"] = b["views"] - a["views"]
        else:
            entry["delta_views"] = b["views"] - a["views"]
            if entry["delta_views"] < 0:
                entry["status"] = "suspect_negative_delta"
            else:
                entry["velocity_per_hour"] = entry["delta_views"] / delta_hours
                entry["status"] = "ok"
        out.append(entry)
    return out


def _public_snapshot(snap):
    if snap is None:
        return None
    return {k: snap.get(k) for k in (
        "video_id", "channel_id", "published_at_utc", "observed_at_utc",
        "duration_sec", "language", "language_original", "language_provenance",
        "views", "likes", "comments", "subscribers", "format", "niche",
        "source_url", "source_kind", "age_hours", "age_days")}


def analyze_snapshots(raw_snapshots, focal_video_id, scope="own_channel",
                      target_age_days=7, tolerance_days=None,
                      dedupe_policy="keep_first",
                      outlier_ratio_threshold=2.0, duration_ratio=2.0,
                      views_per_subscriber_floor=1.0,
                      views_per_subscriber_discovery=10.0):
    if scope not in SCOPES:
        raise ValueError(f"scope invalido: {scope!r}")
    if target_age_days not in TARGET_AGES_DAYS:
        raise ValueError(f"target_age_days deve ser um de {TARGET_AGES_DAYS}: {target_age_days!r}")
    def _finite_float(name, value):
        if value is None or isinstance(value, bool):
            raise ValueError(f"{name} deve ser numero finito")
        try:
            fval = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} deve ser numero finito") from None
        if not math.isfinite(fval):
            raise ValueError(f"{name} deve ser numero finito (NaN/infinito rejeitados)")
        return fval

    if tolerance_days is None:
        tolerance_days = DEFAULT_TOLERANCES_DAYS[target_age_days]
    tolerance_days = _finite_float("tolerance_days", tolerance_days)
    if tolerance_days < 0:
        raise ValueError("tolerance_days nao pode ser negativa")
    if not isinstance(focal_video_id, str) or not focal_video_id.strip():
        raise ValueError("focal_video_id obrigatorio")
    outlier_ratio_threshold = _finite_float(
        "outlier_ratio_threshold", outlier_ratio_threshold)
    if outlier_ratio_threshold <= 0:
        raise ValueError("outlier_ratio_threshold deve ser positivo")
    duration_ratio = _finite_float("duration_ratio", duration_ratio)
    if duration_ratio < 1:
        raise ValueError("duration_ratio deve ser >= 1")
    views_per_subscriber_floor = _finite_float(
        "views_per_subscriber_floor", views_per_subscriber_floor)
    if views_per_subscriber_floor <= 0:
        raise ValueError("views_per_subscriber_floor deve ser positivo")
    views_per_subscriber_discovery = _finite_float(
        "views_per_subscriber_discovery", views_per_subscriber_discovery)
    if views_per_subscriber_discovery < views_per_subscriber_floor:
        raise ValueError("views_per_subscriber_discovery deve ser >= o piso")
    focal_video_id = focal_video_id.strip()

    reasons = []

    def reason(code, detail):
        reasons.append({"code": code, "detail": detail})

    # --- normalizacao + idade -------------------------------------------------
    normalized, invalid = [], []
    for idx, raw in enumerate(raw_snapshots):
        snap, issues = normalize_snapshot(raw, idx)
        if snap is None:
            invalid.append({"original_index": idx,
                            "video_id": raw.get("video_id") if isinstance(raw, dict) else None,
                            "reasons": issues})
            continue
        published = parse_utc(snap["published_at_utc"])
        observed = parse_utc(snap["observed_at_utc"])
        age_hours = (observed - published).total_seconds() / 3600.0
        if age_hours < 0:
            invalid.append({"original_index": idx, "video_id": snap["video_id"],
                            "reasons": ["observed_before_published"]})
            continue
        snap["age_hours"] = age_hours
        snap["age_days"] = age_hours / 24.0
        normalized.append(snap)

    # --- dedupe explicito ------------------------------------------------------
    kept, duplicate_groups = dedupe_snapshots(normalized, dedupe_policy)

    # --- focal ------------------------------------------------------------------
    focal_snaps = [s for s in kept if s["video_id"] == focal_video_id]
    in_window = [s for s in focal_snaps
                 if abs(s["age_days"] - target_age_days) <= tolerance_days]
    in_window.sort(key=lambda s: (abs(s["age_days"] - target_age_days),
                                  s["observed_at_utc"], s["original_index"]))
    focal_snap = in_window[0] if in_window else None
    focal_channel = (focal_snap["channel_id"] if focal_snap
                     else (focal_snaps[-1]["channel_id"] if focal_snaps else None))
    focal_velocities = _velocities_for_video(focal_snaps)
    if not focal_snaps:
        reason("focal_not_found", f"nenhum snapshot valido de {focal_video_id!r}")
    elif focal_snap is None:
        reason("focal_snapshot_outside_cohort_tolerance",
               f"nenhum snapshot do focal com idade em D{target_age_days}±{tolerance_days:g}d "
               f"(idades dias: {[round(s['age_days'], 3) for s in focal_snaps]})")
    elif focal_snap["views"] is None:
        reason("focal_views_missing_or_zero",
               "views do focal nulas (zero/ausente => null; sem fallback)")

    # --- baseline compativel ------------------------------------------------------
    excluded, candidates_by_video = [], {}
    if focal_channel is None:
        reason("baseline_not_evaluable", "canal do focal desconhecido")
    else:
        ref = focal_snap or focal_snaps[-1]
        for snap in kept:
            if snap["video_id"] == focal_video_id:
                continue  # focal sempre fora da baseline, em qualquer snapshot
            first = ("scope_channel_mismatch" if
                     (scope == "own_channel" and snap["channel_id"] != focal_channel) or
                     (scope == "peers" and snap["channel_id"] == focal_channel) else None)
            if first:
                excluded.append({**_public_snapshot(snap), "exclusion_reason": first})
                continue
            if abs(snap["age_days"] - target_age_days) > tolerance_days:
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "age_outside_cohort_tolerance"})
                continue
            if snap["views"] is None:
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "views_missing_or_zero"})
                continue
            if ref["language"] is None or snap["language"] is None:
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "language_unknown"})
                continue
            if snap["language"] != ref["language"]:
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "language_mismatch"})
                continue
            if (not ref["language_provenance"] or not snap["language_provenance"]
                    or ref["language_provenance"] in WEAK_LANGUAGE_PROVENANCE
                    or snap["language_provenance"] in WEAK_LANGUAGE_PROVENANCE):
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "language_provenance_missing_or_weak"})
                continue
            if ref["format"] is not None and snap["format"] != ref["format"]:
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "format_mismatch_or_unknown"})
                continue
            if ref["niche"] is not None and snap["niche"] != ref["niche"]:
                excluded.append({**_public_snapshot(snap),
                                 "exclusion_reason": "niche_mismatch_or_unknown"})
                continue
            if ref["duration_sec"] is not None:
                if snap["duration_sec"] is None:
                    excluded.append({**_public_snapshot(snap),
                                     "exclusion_reason": "duration_unknown"})
                    continue
                lo, hi = ref["duration_sec"] / duration_ratio, ref["duration_sec"] * duration_ratio
                if not (lo <= snap["duration_sec"] <= hi):
                    excluded.append({**_public_snapshot(snap),
                                     "exclusion_reason": "duration_outside_band"})
                    continue
            candidates_by_video.setdefault(snap["video_id"], []).append(snap)
        if focal_snap is not None and focal_snap["duration_sec"] is None:
            reason("duration_filter_inactive",
                   "duration_sec do focal nula; filtro de duracao nao aplicado")

    baseline = []
    for video_id, snaps in candidates_by_video.items():
        snaps_sorted = sorted(snaps, key=lambda s: (abs(s["age_days"] - target_age_days),
                                                    s["observed_at_utc"],
                                                    s["original_index"]))
        baseline.append(snaps_sorted[0])  # um snapshot por video: o mais proximo do alvo
        for extra in snaps_sorted[1:]:
            excluded.append({**_public_snapshot(extra),
                             "exclusion_reason": "superseded_by_closer_snapshot_same_video"})
    baseline.sort(key=lambda s: s["video_id"])
    baseline_views = [s["views"] for s in baseline]
    n = len(baseline)
    channels = sorted({s["channel_id"] for s in baseline if s["channel_id"]})
    max_share = None
    if n and channels:
        counts = {}
        for s in baseline:
            counts[s["channel_id"]] = counts.get(s["channel_id"], 0) + 1
        max_share = max(counts.values()) / n

    # --- minimos explicitos -------------------------------------------------------
    required_n = 10 if scope == "own_channel" else 20
    insufficient = []
    if n < required_n:
        insufficient.append(f"cohort_n={n} abaixo do minimo {required_n} ({scope})")
    if scope == "peers":
        if channels and len(channels) < 5:  # campos presentes => gate aplicado
            insufficient.append(f"cohort_channels={len(channels)} abaixo do minimo 5 (peers)")
        if max_share is not None and max_share > 0.25:
            insufficient.append(f"cohort_max_channel_share={max_share:.3f} acima de 0.25 (peers)")

    median_views = float(median(baseline_views)) if baseline_views else None
    q1 = percentile(baseline_views, 25)
    q3 = percentile(baseline_views, 75)
    sufficient = not insufficient and focal_snap is not None and focal_snap["views"] is not None
    if insufficient:
        for detail in insufficient:
            reason("insufficient_cohort", detail)
    if median_views is not None and median_views <= 0:
        sufficient = False
        reason("baseline_median_not_positive", "mediana da baseline nao positiva; sem fallback")

    ratio = None
    if sufficient and median_views:
        ratio = focal_snap["views"] / median_views
    if ratio is None and not insufficient and focal_snap is not None and focal_snap["views"] is not None:
        reason("outlier_ratio_not_computable", "razao nao computavel nas condicoes declaradas")
    if ratio is None and insufficient:
        reason("outlier_ratio_null_due_to_insufficient_cohort",
               "multiplicador nao publicado com coorte insuficiente (sem score fabricado)")

    if ratio is None:
        classification, confidence = "insufficient_data", "low"
    elif ratio >= float(outlier_ratio_threshold):
        classification, confidence = "outlier", "moderate"
        reason("outlier_ratio_at_or_above_threshold",
               f"views_focal/mediana = {ratio:.4f} >= {float(outlier_ratio_threshold):g} "
               f"(D{target_age_days}±{tolerance_days:g}d, n={n})")
    else:
        classification, confidence = "not_outlier", "moderate"
        reason("outlier_ratio_below_threshold",
               f"views_focal/mediana = {ratio:.4f} < {float(outlier_ratio_threshold):g} "
               f"(D{target_age_days}±{tolerance_days:g}d, n={n})")
    # Diagnostico separado: resultado so pela razao vs mediana (nao e a
    # classificacao pelo criterio combinado quando views/inscritos bloqueia).
    median_ratio_diagnostic = classification if ratio is not None else None
    # --- criterio registrado views_per_subscriber (GCI-028; base Notion) -------
    vps_floor = float(views_per_subscriber_floor)
    vps_discovery = float(views_per_subscriber_discovery)
    vps_value = None
    if (focal_snap is not None and focal_snap["views"] is not None
            and focal_snap["subscribers"]):
        vps_value = focal_snap["views"] / focal_snap["subscribers"]
    subset_with_subs = [s for s in baseline if s["subscribers"]]
    cohort_with_subs = len(subset_with_subs)
    sub_channels = sorted({s["channel_id"] for s in subset_with_subs if s["channel_id"]})
    sub_max_share = None
    if subset_with_subs and sub_channels:
        sub_counts = {}
        for s in subset_with_subs:
            sub_counts[s["channel_id"]] = sub_counts.get(s["channel_id"], 0) + 1
        sub_max_share = max(sub_counts.values()) / cohort_with_subs
    subset_locks_ok = bool(
        cohort_with_subs >= required_n
        and (scope == "own_channel"
             or (len(sub_channels) >= 5 and sub_max_share is not None
                 and sub_max_share <= 0.25)))
    cohort_commensurable = bool(n and subset_locks_ok)
    if vps_value is None:
        vps_band = "unknown"
    elif vps_value >= vps_discovery:
        vps_band = "discovery_strong"
    elif vps_value >= vps_floor:
        vps_band = "breaking_out"
    else:
        vps_band = "within_subscriber_base"
    # Recalculado apos as travas: so marca quando o piso efetivamente rebaixa.
    vps_blocks_outlier = False
    vps_blockers = []
    if vps_value is None:
        vps_blockers.append("missing_denominator")
        reason("views_per_subscriber_not_computable",
               "inscritos do focal ausentes/zero no snapshot; criterio nao registrado "
               "(unknown), applied=false; razao vs mediana fica apenas como "
               "diagnostico separado (median_ratio_diagnostic)")
    else:
        reason("views_per_subscriber_registered",
               f"views/inscritos = {vps_value:.4f} (banda {vps_band}; "
               f"piso {vps_floor:g}, descoberta {vps_discovery:g}; "
               f"coorte com inscritos {cohort_with_subs}/{n})")
        if vps_band == "discovery_strong":
            reason("views_per_subscriber_discovery_strong",
                   "views/inscritos acima do limiar de descoberta no snapshot; "
                   "proxy registrado, sem inferencia sobre a origem das views")
        if not cohort_commensurable and n:
            vps_blockers.append("sparse_subscriber_subset")
            reason("views_per_subscriber_cohort_sparse",
                   f"subconjunto com inscritos {cohort_with_subs}/{n} em "
                   f"{len(sub_channels)} canais (max_share={sub_max_share}) fora das "
                   f"travas tamanho>={required_n}"
                   + (", canais>=5, max_share<=0.25 (peers)" if scope == "peers" else "")
                   + "; classificacao combinada bloqueada")
    vps_blocks_outlier = bool(not vps_blockers and classification == "outlier"
                              and vps_band == "within_subscriber_base")
    vps_blocks_classification = bool(vps_blockers and ratio is not None)
    if vps_blocks_classification:
        classification, confidence = "insufficient_data", "low"
        reason("views_per_subscriber_blocks_classification",
               f"criterio combinado bloqueado ({', '.join(vps_blockers)}); "
               "applied=false; resultado por mediana apenas em median_ratio_diagnostic")
    elif vps_blocks_outlier:
        classification = "not_outlier"
        reason("views_per_subscriber_below_floor_blocks_outlier",
               f"views/inscritos = {vps_value:.4f} < piso {vps_floor:g}: proxy abaixo "
               "do piso registrado; razao vs mediana isolada nao classifica outlier")
    views_per_subscriber_criterion = {
        "value": vps_value,
        "band": vps_band,
        "floor": vps_floor,
        "discovery_threshold": vps_discovery,
        "registered": bool(vps_value is not None),
        "applied": bool(classification != "insufficient_data"),
        "blocks_outlier": vps_blocks_outlier,
        "blocks_classification": vps_blocks_classification,
        "cohort_with_subscribers_n": cohort_with_subs,
        "cohort_subscribers_channels": len(sub_channels),
        "cohort_subscribers_max_channel_share": sub_max_share,
        "cohort_n": n,
        "cohort_commensurable": cohort_commensurable,
        "definition": "views do snapshot focal / subscribers do mesmo snapshot; "
                      "proxy views/inscritos, sem inferir a origem das views "
                      "nem taxa de conversao em inscritos",
    }
    if classification != "insufficient_data":
        reason("confidence_capped_at_moderate",
               "sem replicacao independente nesta execucao; confianca nao sobe a high")

    # --- controles P40-60 / <=P25 (quando ha coorte) --------------------------------
    def pick_control(predicate, anchor):
        pool = [s for s in baseline if predicate(percentile_rank(s["views"], baseline_views))]
        if not pool:
            return None
        pool.sort(key=lambda s: (abs(percentile_rank(s["views"], baseline_views) - anchor),
                                 abs(s["age_days"] - target_age_days), s["video_id"]))
        s = pool[0]
        return {"video_id": s["video_id"], "channel_id": s["channel_id"],
                "views": s["views"], "age_days": s["age_days"],
                "percentile_rank": percentile_rank(s["views"], baseline_views)}

    controls = {"median_p40_60": None, "weak_le_p25": None,
                "selection_rule": "mais proximo do percentil-ancora (50 / 25); "
                                  "desempate por proximidade da idade-alvo e video_id",
                "exploratory_only": bool(insufficient)}
    if n >= 2:
        controls["median_p40_60"] = pick_control(lambda r: 40 <= r <= 60, 50)
        controls["weak_le_p25"] = pick_control(lambda r: r <= 25, 25)
    if controls["median_p40_60"] is None or controls["weak_le_p25"] is None:
        reason("controls_unavailable",
               "sem candidato em P40-60 e/ou <=P25 na coorte disponivel")

    # --- lifetime vs velocidade observada (separados) --------------------------------
    lifetime = None
    diagnostics = {"likes_per_1000_views": None, "comments_per_1000_views": None,
                   "views_per_subscriber": None}
    if focal_snap is not None:
        if focal_snap["views"] is not None and focal_snap["age_days"] > 0:
            lifetime = focal_snap["views"] / focal_snap["age_days"]
        if focal_snap["views"]:
            if focal_snap["likes"] is not None:
                diagnostics["likes_per_1000_views"] = 1000.0 * focal_snap["likes"] / focal_snap["views"]
            if focal_snap["comments"] is not None:
                diagnostics["comments_per_1000_views"] = 1000.0 * focal_snap["comments"] / focal_snap["views"]
            diagnostics["views_per_subscriber"] = vps_value

    return {
        "schema_version": SCHEMA_VERSION,
        "focal_video_id": focal_video_id,
        "parameters": {
            "scope": scope, "target_age_days": target_age_days,
            "tolerance_days": tolerance_days, "dedupe_policy": dedupe_policy,
            "outlier_ratio_threshold": float(outlier_ratio_threshold),
            "duration_ratio": float(duration_ratio),
            "views_per_subscriber_floor": vps_floor,
            "views_per_subscriber_discovery": vps_discovery,
            "minimums": {"own_channel_n": 10, "peers_n": 20, "peers_channels": 5,
                         "peers_max_channel_share": 0.25},
        },
        "classification": classification,
        "confidence": confidence,
        "outlier_ratio": ratio,
        "median_ratio_diagnostic": median_ratio_diagnostic,
        "views_per_subscriber": vps_value,
        "views_per_subscriber_criterion": views_per_subscriber_criterion,
        "reasons": reasons,
        "focal": {
            "channel_id": focal_channel,
            "snapshot": _public_snapshot(focal_snap),
            "lifetime_avg_views_per_day": lifetime,
            "lifetime_definition": "views do snapshot focal / idade em dias (media desde a publicacao; nao e velocidade de janela)",
            "observed_velocities": focal_velocities,
            "velocity_definition": "delta_views/delta_horas entre snapshots validos consecutivos do mesmo video",
            "diagnostics": diagnostics,
        },
        "cohort": {
            "scope": scope, "target_age_days": target_age_days,
            "tolerance_days": tolerance_days,
            "n": n, "distinct_channels": len(channels), "channels": channels,
            "max_channel_share": max_share,
            "median_views": median_views, "q1_views": q1, "q3_views": q3,
            "iqr_views": (q3 - q1) if (q1 is not None and q3 is not None) else None,
            "baseline_video_ids": [s["video_id"] for s in baseline],
            "baseline": [_public_snapshot(s) for s in baseline],
            "excluded_candidates": excluded,
            "excluded_by_reason": _count_by(excluded, "exclusion_reason"),
            "sufficient_for_classification": bool(sufficient and ratio is not None),
        },
        "controls": controls,
        "dedupe": {
            "policy": dedupe_policy,
            "input_count": len(raw_snapshots),
            "invalid_count": len(invalid),
            "kept_count": len(kept),
            "duplicate_groups": duplicate_groups,
            "rejected_duplicate_count": sum(len(g["rejected_original_indices"])
                                            for g in duplicate_groups),
        },
        "invalid_snapshots": invalid,
    }


def _count_by(items, key):
    counts = {}
    for item in items:
        counts[item[key]] = counts.get(item[key], 0) + 1
    return dict(sorted(counts.items()))
