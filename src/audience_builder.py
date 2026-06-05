"""Audience selection and dynamic prospect recommendation scoring."""

from __future__ import annotations

import pandas as pd

TAG_LABELS = {
    "avm": "AVM",
    "aneurysm": "Aneurysm",
    "vascular malformation": "Vascular malformation",
    "endovascular": "Endovascular",
    "bypass": "Bypass",
    "radiosurgery": "Radiosurgery",
    "occlusive disease": "Occlusive disease",
    "revascularization": "Revascularization",
    "staged treatment": "Staged treatment",
    "monitoring threshold": "Monitoring threshold",
    "intervention selection": "Intervention selection",
}

DEFAULT_AUDIENCE_WEIGHTS = {
    "anchor": {
        "Topic expertise overlap": 40,
        "Recent activity": 25,
        "Prior meaningful contributions": 25,
        "Adds a useful perspective or practice setting": 10,
    },
    "lapsed": {
        "Topic expertise overlap": 40,
        "Prior engagement with relevant discussions": 25,
        "Recency of lapse": 20,
        "Survey interest": 15,
    },
    "external": {
        "Topic expertise overlap": 35,
        "Subspecialty match": 25,
        "Adds a missing practice-setting perspective": 20,
        "Institution diversity": 10,
        "Possible peer connection": 10,
    },
}

SCORING_RULES = {
    "anchor": [
        "Topic expertise overlap: matched selected Round tags divided by selected Round tags.",
        "Recent activity: active weeks in the last four weeks divided by four.",
        "Prior meaningful contributions: contribution count capped at six meaningful contributions.",
        "Perspective diversity: community, private-practice, or hybrid settings score highest; academic settings score as partially diverse.",
    ],
    "lapsed": [
        "Topic expertise overlap: matched selected Round tags divided by selected Round tags.",
        "Prior relevant engagement: prior Round opens and follows in the last four weeks, each capped.",
        "Lapse recency: more recent last activity scores higher, using fixed day bands.",
        "Survey interest: synthetic interest score divided by ten.",
    ],
    "external": [
        "Topic expertise overlap: matched selected Round tags divided by selected Round tags.",
        "Subspecialty match: exact selected subspecialty match scores highest; adjacent prospects receive partial credit.",
        "Missing-perspective signal: practice setting not yet represented by anchor contributors.",
        "Institution diversity: institution not yet represented by anchor contributors.",
        "Possible peer connection: binary internal operational signal only.",
    ],
}


def display_name(name: str) -> str:
    """Remove deterministic internal suffixes from synthetic display names."""
    parts = str(name).split()
    if parts and parts[-1].isdigit():
        return " ".join(parts[:-1])
    return str(name)


def parse_tags(value: str | float) -> set[str]:
    if pd.isna(value):
        return set()
    return {tag.strip().lower() for tag in str(value).split(";") if tag.strip()}


def format_tag(tag: str) -> str:
    tag = str(tag).strip().lower()
    return TAG_LABELS.get(tag, tag.title())


def format_tags(tags: str | set[str] | list[str], limit: int | None = None) -> str:
    if isinstance(tags, str):
        parsed = sorted(parse_tags(tags))
    else:
        parsed = sorted(str(tag).strip().lower() for tag in tags if str(tag).strip())
    if limit is not None:
        parsed = parsed[:limit]
    return "; ".join(format_tag(tag) for tag in parsed)


def round_tags(round_idea: dict) -> set[str]:
    return {tag.strip().lower() for tag in round_idea.get("expertise_tags", [])}


def valid_weights(weights: dict[str, int | float]) -> bool:
    return abs(sum(float(value) for value in weights.values()) - 100) < 0.01


def score_from_components(components: dict[str, float], weights: dict[str, int | float]) -> float:
    """Return a transparent weighted sum from bounded components and percent weights."""
    if not valid_weights(weights):
        raise ValueError("Audience scoring weights must sum to 100%.")
    score = sum(max(0, min(100, float(components[name]))) * (float(weight) / 100) for name, weight in weights.items())
    return round(score, 1)


def weighted_breakdown(components: dict[str, float], weights: dict[str, int | float]) -> list[dict[str, float | str]]:
    return [
        {
            "factor": name,
            "component_score": round(max(0, min(100, float(components[name]))), 1),
            "weight": float(weight),
            "points": round(max(0, min(100, float(components[name]))) * (float(weight) / 100), 1),
        }
        for name, weight in weights.items()
    ]


def _expertise_overlap_score(candidate_tags: str, selected_tags: set[str]) -> tuple[float, set[str]]:
    if not selected_tags:
        return 0.0, set()
    overlap = parse_tags(candidate_tags) & selected_tags
    return round((len(overlap) / len(selected_tags)) * 100, 1), overlap


def _perspective_score(practice_setting: str) -> float:
    setting = str(practice_setting).lower()
    if any(label in setting for label in ["private", "community", "hybrid"]):
        return 100.0
    return 50.0


def _lapse_recency_score(last_active_date: str) -> float:
    days = int((pd.Timestamp("2026-05-31") - pd.to_datetime(last_active_date)).days)
    if days <= 21:
        return 100.0
    if days <= 45:
        return 75.0
    if days <= 75:
        return 50.0
    return 25.0


def _prior_engagement_score(row: pd.Series) -> float:
    opened = min(float(row.get("rounds_opened_last_4", 0)) / 6, 1) * 70
    follows = min(float(row.get("follows_last_4", 0)) / 6, 1) * 30
    return round(opened + follows, 1)


def _anchor_components(row: pd.Series, selected_tags: set[str]) -> tuple[dict[str, float], set[str]]:
    expertise, overlap = _expertise_overlap_score(row["expertise_tags"], selected_tags)
    return {
        "Topic expertise overlap": expertise,
        "Recent activity": round(min(float(row["active_weeks_last_4"]) / 4, 1) * 100, 1),
        "Prior meaningful contributions": round(min(float(row["contributions_last_4"]) / 6, 1) * 100, 1),
        "Adds a useful perspective or practice setting": _perspective_score(row["practice_setting"]),
    }, overlap


def _lapsed_components(row: pd.Series, selected_tags: set[str]) -> tuple[dict[str, float], set[str]]:
    expertise, overlap = _expertise_overlap_score(row["expertise_tags"], selected_tags)
    return {
        "Topic expertise overlap": expertise,
        "Prior engagement with relevant discussions": _prior_engagement_score(row),
        "Recency of lapse": _lapse_recency_score(row["last_active_date"]),
        "Survey interest": round(min(float(row["survey_interest_score"]) / 10, 1) * 100, 1),
    }, overlap


def _add_scoring_columns(
    candidates: pd.DataFrame,
    selected_tags: set[str],
    weights: dict[str, int | float],
    audience_type: str,
) -> pd.DataFrame:
    output = candidates.copy()
    component_fn = _anchor_components if audience_type == "anchor" else _lapsed_components
    rows = [component_fn(row, selected_tags) for _, row in output.iterrows()]
    components = [item[0] for item in rows]
    overlaps = [item[1] for item in rows]
    output["score_components"] = components
    output["score_breakdown"] = [weighted_breakdown(component, weights) for component in components]
    output["recommendation_score"] = [score_from_components(component, weights) for component in components]
    output["topic_overlap_count"] = [len(overlap) for overlap in overlaps]
    output["topic_overlap_labels"] = [format_tags(overlap) if overlap else "Related neurosurgery expertise" for overlap in overlaps]
    output["display_expertise_tags"] = output["expertise_tags"].map(format_tags)
    return output


def select_anchor_contributors(
    members: pd.DataFrame,
    subspecialty: str,
    round_idea: dict,
    weights: dict[str, int | float] | None = None,
    limit: int = 6,
) -> pd.DataFrame:
    weights = weights or DEFAULT_AUDIENCE_WEIGHTS["anchor"]
    candidates = members[
        (members["subspecialty"] == subspecialty)
        & (members["active_weeks_last_4"] >= 2)
        & (members["contributions_last_4"] >= 1)
    ].copy()
    candidates = _add_scoring_columns(candidates, round_tags(round_idea), weights, "anchor")
    candidates["recommended_action"] = "Invite as anchor contributor"
    return candidates.sort_values(
        ["recommendation_score", "topic_overlap_count", "contributions_last_4", "active_weeks_last_4"],
        ascending=False,
    ).head(limit)


def select_lapsed_members(
    members: pd.DataFrame,
    subspecialty: str,
    round_idea: dict,
    weights: dict[str, int | float] | None = None,
    limit: int = 6,
) -> pd.DataFrame:
    weights = weights or DEFAULT_AUDIENCE_WEIGHTS["lapsed"]
    candidates = members[
        (members["subspecialty"] == subspecialty)
        & (members["active_weeks_last_4"] <= 1)
        & ((members["rounds_opened_last_4"] >= 1) | (members["survey_interest_score"] >= 7))
    ].copy()
    candidates = _add_scoring_columns(candidates, round_tags(round_idea), weights, "lapsed")
    candidates["recommended_action"] = "Reactivate with specific Round invite"
    return candidates.sort_values(
        ["recommendation_score", "topic_overlap_count", "rounds_opened_last_4", "survey_interest_score"],
        ascending=False,
    ).head(limit)


def represented_signals(anchor_members: pd.DataFrame) -> tuple[set[str], set[str]]:
    institutions = set(anchor_members.get("institution", pd.Series(dtype=str)).dropna().astype(str))
    settings = set(anchor_members.get("practice_setting", pd.Series(dtype=str)).dropna().astype(str))
    return institutions, settings


def score_external_prospects(
    prospects: pd.DataFrame,
    round_idea: dict,
    anchor_members: pd.DataFrame,
    weights: dict[str, int | float] | None = None,
    limit: int = 8,
) -> pd.DataFrame:
    weights = weights or DEFAULT_AUDIENCE_WEIGHTS["external"]
    selected_tags = round_tags(round_idea)
    selected_subspecialty = round_idea.get("subspecialty") or ""
    represented_institutions, represented_settings = represented_signals(anchor_members)
    rows = []

    for _, prospect in prospects.iterrows():
        prospect_tags = parse_tags(prospect["expertise_tags"])
        overlap = selected_tags & prospect_tags
        subspecialty_match = prospect["subspecialty"] == selected_subspecialty
        institution_diversity = prospect["institution"] not in represented_institutions
        setting_diversity = prospect["practice_setting"] not in represented_settings
        peer_connection = bool(str(prospect.get("possible_peer_connection", "")).strip())
        missing_perspective = bool(overlap) and (institution_diversity or setting_diversity)

        components = {
            "Topic expertise overlap": round((len(overlap) / len(selected_tags)) * 100, 1) if selected_tags else 0.0,
            "Subspecialty match": 100.0 if subspecialty_match else 40.0,
            "Adds a missing practice-setting perspective": 100.0 if setting_diversity else 0.0,
            "Institution diversity": 100.0 if institution_diversity else 0.0,
            "Possible peer connection": 100.0 if peer_connection else 0.0,
        }
        score = score_from_components(components, weights)

        signals = {
            "subspecialty_match": subspecialty_match,
            "expertise_overlap": sorted(overlap),
            "missing_perspective": missing_perspective,
            "institution_diversity": institution_diversity,
            "practice_setting_diversity": setting_diversity,
            "possible_peer_connection": prospect.get("possible_peer_connection", ""),
        }
        row = prospect.to_dict()
        row["recommendation_score"] = score
        row["score_components"] = components
        row["score_breakdown"] = weighted_breakdown(components, weights)
        row["recommended_action"] = "Review for external Round invitation"
        row["signals"] = signals
        row["topic_overlap_labels"] = format_tags(overlap) if overlap else "Related neurosurgery expertise"
        row["display_expertise_tags"] = format_tags(prospect["expertise_tags"])
        row["why_this_physician"] = build_why_explanation(prospect, round_idea, signals, score)
        rows.append(row)

    return pd.DataFrame(rows).sort_values("recommendation_score", ascending=False).head(limit)


def build_why_explanation(prospect: pd.Series | dict, round_idea: dict, signals: dict, score: float) -> str:
    name = display_name(prospect["name"])
    expertise = format_tags(signals["expertise_overlap"]) or "Related neurosurgery expertise"
    missing = (
        "Adds an institution or practice setting not yet represented"
        if signals["missing_perspective"]
        else "Potentially reinforces an already represented perspective"
    )
    peer = signals["possible_peer_connection"] or "No explicit peer signal"
    return (
        "**Why this recommendation may be worth reviewing**\n\n"
        f"{name} could strengthen this Round by adding a relevant {round_idea.get('subspecialty')} perspective.\n\n"
        f"* **Subspecialty match:** {prospect['subspecialty'] if signals['subspecialty_match'] else 'Adjacent or related'}\n"
        f"* **Relevant expertise:** {expertise}\n"
        f"* **Missing perspective:** {missing}\n"
        f"* **Peer signal:** {peer}\n"
        f"* **Practice setting:** {prospect['practice_setting']}\n"
        f"* **Invitation fit:** {score:.1f}/100"
    )


def build_audience(
    members: pd.DataFrame,
    prospects: pd.DataFrame,
    subspecialty: str,
    round_idea: dict,
    weights: dict[str, dict[str, int | float]] | None = None,
) -> dict[str, pd.DataFrame]:
    weights = weights or DEFAULT_AUDIENCE_WEIGHTS
    enriched_round = dict(round_idea)
    enriched_round["subspecialty"] = subspecialty
    anchors = select_anchor_contributors(members, subspecialty, enriched_round, weights["anchor"])
    lapsed = select_lapsed_members(members, subspecialty, enriched_round, weights["lapsed"])
    external = score_external_prospects(prospects, enriched_round, anchors, weights["external"])
    return {"anchors": anchors, "lapsed": lapsed, "external": external}
