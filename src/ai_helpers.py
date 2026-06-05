"""Optional live AI-assisted copy refinement helpers.

The deterministic Stage 1 workflow remains the system of record. This module
only refines drafting copy after an explicit user action in the UI.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

TEMPLATE_MODE = "Template demo mode"
LIVE_MODE = "Live AI-assisted drafting mode"
TEMPLATE_STATUS = "Template mode"
LIVE_CONFIGURED_STATUS = "Live AI configured"
LIVE_CONNECTED_STATUS = "Live AI connected"
LIVE_UNAVAILABLE_STATUS = "Live AI unavailable: using templates"
DEFAULT_MODEL = "gpt-5.4-mini"
SAFE_WARNING = "Live AI is unavailable right now, so the deterministic template is shown."
PUBLIC_DEMO_NOTE = "Live AI refinement is disabled in the public portfolio demo."


class ExternalProspectRefinement(BaseModel):
    why_recommendation: str = Field(..., min_length=1)
    outreach_draft: str = Field(..., min_length=1)


class OutreachRefinement(BaseModel):
    outreach_draft: str = Field(..., min_length=1)


@dataclass(frozen=True)
class AIConfig:
    api_key: str | None
    model: str
    public_demo_mode: bool = True

    @property
    def configured(self) -> bool:
        return bool(self.api_key) and not self.public_demo_mode


@dataclass(frozen=True)
class AIResult:
    ok: bool
    status: str
    warning: str | None = None
    why_recommendation: str | None = None
    outreach_draft: str | None = None


def load_ai_config() -> AIConfig:
    """Load optional AI configuration without printing or exposing secrets."""
    public_demo = is_public_demo_mode()
    if public_demo:
        return AIConfig(api_key=None, model=os.getenv("OPENAI_MODEL") or DEFAULT_MODEL, public_demo_mode=True)
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY") or None
    model = os.getenv("OPENAI_MODEL") or DEFAULT_MODEL
    return AIConfig(api_key=api_key, model=model, public_demo_mode=False)


def is_public_demo_mode() -> bool:
    """Default to safe public-demo behavior unless explicitly disabled locally."""
    return (os.getenv("PUBLIC_DEMO_MODE", "true").strip().lower() not in {"false", "0", "no", "off"})


def get_connection_status(
    mode: str = TEMPLATE_MODE,
    *,
    unavailable: bool = False,
    connected: bool = False,
    config: AIConfig | None = None,
) -> str:
    """Return the visible drafting status without making any API call."""
    if mode == TEMPLATE_MODE:
        return TEMPLATE_STATUS
    if unavailable:
        return LIVE_UNAVAILABLE_STATUS
    config = config or load_ai_config()
    if config.public_demo_mode:
        return LIVE_UNAVAILABLE_STATUS
    if not config.configured:
        return LIVE_UNAVAILABLE_STATUS
    if connected:
        return LIVE_CONNECTED_STATUS
    return LIVE_CONFIGURED_STATUS


def refinement_cache_key(round_id: str, physician_id: str, audience_type: str) -> str:
    return f"ai_refinement::{round_id}::{physician_id}::{audience_type}"


def _instructions() -> str:
    return (
        "You refine operational growth-planning copy for an internal physician community prototype. "
        "Keep writing concise, natural, and specific to the selected community Round. Do not provide medical advice, "
        "judge clinical correctness, claim AI selected or evaluated the physician, or use generic platform marketing. "
        "Preserve physician judgment and human review. For outreach_draft, return only the ready-to-review email body: "
        "do not include UI labels, Markdown headings, review warnings, explanatory headers, JSON artifacts, or phrases "
        "such as Draft only or Human review required before sending. Keep why_recommendation separate from the email body. "
        "For external prospects, incorporate one or two concrete operationally relevant reasons when available, such as "
        "relevant expertise, practice-setting diversity, institution diversity, or a missing-perspective signal. "
        "Do not mention peer-network signals in the outreach_draft, including shared fellowship network, shared "
        "professional network, peer connection, or relationships to other participants. Sign outreach drafts as "
        "GrowthLoop team. Avoid these phrases: synthetic profile, AI selected you, the model determined, clinically "
        "correct, recommended treatment, uniquely qualified."
    )


def build_model_input(context: dict[str, Any], *, include_peer_signal: bool = True) -> str:
    allowed = {
        "selected_round_id",
        "selected_round_question",
        "selected_subspecialty",
        "audience_type",
        "physician_display_name",
        "institution",
        "practice_setting",
        "relevant_expertise_signals",
        "missing_perspective_signal",
        "peer_connection_signal",
        "deterministic_explanation",
        "deterministic_outreach_draft",
    }
    if not include_peer_signal:
        allowed = allowed - {"peer_connection_signal"}
    minimal_context = {key: context.get(key) for key in allowed if context.get(key)}
    return json.dumps(minimal_context, ensure_ascii=True, indent=2)


def _parse_response(client: OpenAI, model: str, context: dict[str, Any], text_format: type[BaseModel]) -> BaseModel:
    response = client.responses.parse(
        model=model,
        instructions=_instructions(),
        input=build_model_input(
            context,
            include_peer_signal=text_format is ExternalProspectRefinement,
        ),
        text_format=text_format,
        max_output_tokens=700,
    )
    parsed = getattr(response, "output_parsed", None)
    if parsed is None:
        raise ValueError("AI response did not include parsed structured output.")
    return parsed


def refine_external_prospect(
    context: dict[str, Any],
    *,
    config: AIConfig | None = None,
    client: OpenAI | None = None,
) -> AIResult:
    config = config or load_ai_config()
    if not config.configured:
        return AIResult(ok=False, status=LIVE_UNAVAILABLE_STATUS, warning=SAFE_WARNING)
    try:
        client = client or OpenAI(api_key=config.api_key)
        parsed = _parse_response(client, config.model, context, ExternalProspectRefinement)
        if not isinstance(parsed, ExternalProspectRefinement):
            parsed = ExternalProspectRefinement.model_validate(parsed)
        return AIResult(
            ok=True,
            status=LIVE_CONNECTED_STATUS,
            why_recommendation=parsed.why_recommendation,
            outreach_draft=parsed.outreach_draft,
        )
    except (Exception, ValidationError, ValueError):
        return AIResult(ok=False, status=LIVE_UNAVAILABLE_STATUS, warning=SAFE_WARNING)


def refine_outreach_draft(
    context: dict[str, Any],
    *,
    config: AIConfig | None = None,
    client: OpenAI | None = None,
) -> AIResult:
    config = config or load_ai_config()
    if not config.configured:
        return AIResult(ok=False, status=LIVE_UNAVAILABLE_STATUS, warning=SAFE_WARNING)
    try:
        client = client or OpenAI(api_key=config.api_key)
        parsed = _parse_response(client, config.model, context, OutreachRefinement)
        if not isinstance(parsed, OutreachRefinement):
            parsed = OutreachRefinement.model_validate(parsed)
        return AIResult(ok=True, status=LIVE_CONNECTED_STATUS, outreach_draft=parsed.outreach_draft)
    except (Exception, ValidationError, ValueError):
        return AIResult(ok=False, status=LIVE_UNAVAILABLE_STATUS, warning=SAFE_WARNING)


def improve_text_with_ai(template_text: str, *_args: Any, **_kwargs: Any) -> str:
    """Backward-compatible fallback used by Stage 1 tests."""
    return template_text
