"""Deterministic template outreach drafting."""

from __future__ import annotations

from src.audience_builder import display_name, format_tags, parse_tags, round_tags

EXPERTISE_PHRASES = {
    "avm": "AVMs",
    "endovascular": "endovascular approaches",
    "vascular malformation": "vascular malformations",
    "aneurysm": "aneurysm management",
    "bypass": "bypass techniques",
    "occlusive disease": "occlusive disease",
    "revascularization": "revascularization approaches",
    "radiosurgery": "radiosurgery",
    "staged treatment": "staged treatment",
    "monitoring threshold": "monitoring thresholds",
    "intervention selection": "intervention selection",
}


def _last_name(name: str) -> str:
    cleaned = display_name(name).replace("Dr. ", "")
    return cleaned.split()[-1] if cleaned.split() else "Colleague"


def _natural_tag(tag: str) -> str:
    return EXPERTISE_PHRASES.get(tag.strip().lower(), format_tags([tag]).lower())


def _join_natural_phrases(tags: list[str]) -> str:
    phrases = [_natural_tag(tag) for tag in tags]
    if len(phrases) == 1:
        return phrases[0]
    return f"{phrases[0]} and {phrases[1]}"


def _expertise_phrase(tags: str, round_idea: dict) -> str:
    parsed = sorted(parse_tags(tags) & round_tags(round_idea))
    if not parsed:
        parsed = sorted(round_tags(round_idea))
    if not parsed:
        return "your neurosurgery experience"
    preferred = parsed[:2]
    return f"your experience with {_join_natural_phrases(preferred)}"


def generate_outreach_draft(physician: dict, round_idea: dict, audience_type: str) -> str:
    last_name = _last_name(physician.get("name", "Dr. Colleague"))
    expertise = _expertise_phrase(physician.get("expertise_tags", ""), round_idea)
    title = round_idea["round_title"]
    subspecialty = physician.get("subspecialty", "neurosurgery")

    if audience_type == "anchor":
        body = (
            f"We are bringing together a small group of {subspecialty.lower()} neurosurgeons to discuss a question "
            f"where practice still varies meaningfully: {title}\n\n"
            f"Given {expertise}, would you be open to sharing an initial perspective?"
        )
    elif audience_type == "lapsed":
        body = (
            f"We are testing a more focused community Round for {subspecialty.lower()} physicians: {title}\n\n"
            f"Given {expertise}, we thought this might be a more relevant reason to rejoin the discussion. "
            "Would you be open to taking a look?"
        )
    else:
        body = (
            f"We are planning a focused community Round with physicians on a practical gray-zone question: {title}\n\n"
            f"Given {expertise}, your perspective could help broaden the discussion. "
            "Would you be open to reviewing the prompt and contributing if it feels relevant?"
        )

    return (
        "Draft only. Human review required before sending.\n\n"
        f"Hi Dr. {last_name},\n\n"
        f"{body}\n\n"
        "Best,\nGrowthLoop team"
    )
