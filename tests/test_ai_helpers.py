import subprocess
import sys
from types import SimpleNamespace

from src.ai_helpers import (
    AIConfig,
    ExternalProspectRefinement,
    LIVE_MODE,
    LIVE_UNAVAILABLE_STATUS,
    OutreachRefinement,
    build_model_input,
    get_connection_status,
    improve_text_with_ai,
    is_public_demo_mode,
    load_ai_config,
    refinement_cache_key,
    refine_external_prospect,
    refine_outreach_draft,
)


def test_ai_helpers_are_template_only():
    assert get_connection_status() == "Template mode"
    assert improve_text_with_ai("hello") == "hello"


def test_public_demo_mode_is_safe_default(monkeypatch):
    monkeypatch.delenv("PUBLIC_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-token-not-real")
    config = load_ai_config()

    assert is_public_demo_mode()
    assert config.public_demo_mode
    assert not config.configured
    assert config.api_key is None


def test_importing_ai_helpers_does_not_create_client(monkeypatch):
    code = """
import openai
class ExplodingOpenAI:
    def __init__(self, *_args, **_kwargs):
        raise AssertionError('OpenAI client should not be created on import')
openai.OpenAI = ExplodingOpenAI
import src.ai_helpers
print('ok')
"""
    completed = subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True)
    assert completed.stdout.strip() == "ok"


def test_missing_key_falls_back_without_client_call(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    result = refine_external_prospect(
        {"selected_round_question": "Question?"},
        config=AIConfig(None, "test-model", public_demo_mode=False),
    )

    assert not result.ok
    assert result.status == LIVE_UNAVAILABLE_STATUS
    assert result.warning


def test_simulated_api_failure_falls_back_safely():
    class FailingResponses:
        def parse(self, **_kwargs):
            raise RuntimeError("network should not leak")

    client = SimpleNamespace(responses=FailingResponses())
    result = refine_outreach_draft(
        {"deterministic_outreach_draft": "Template"},
        config=AIConfig("test-key", "test-model", public_demo_mode=False),
        client=client,
    )

    assert not result.ok
    assert result.status == LIVE_UNAVAILABLE_STATUS
    assert "network" not in (result.warning or "").lower()


def test_mocked_external_prospect_structured_output_parses():
    parsed = ExternalProspectRefinement(
        why_recommendation="Adds a relevant community perspective.",
        outreach_draft="Hi Dr. Example,\n\nYour community perspective could broaden the discussion.\n\nBest,\nGrowthLoop team",
    )

    class Responses:
        def parse(self, **kwargs):
            assert kwargs["text_format"] is ExternalProspectRefinement
            assert kwargs["model"] == "test-model"
            return SimpleNamespace(output_parsed=parsed)

    result = refine_external_prospect(
        {"selected_round_id": "round-a", "physician_display_name": "Dr. Example"},
        config=AIConfig("test-key", "test-model", public_demo_mode=False),
        client=SimpleNamespace(responses=Responses()),
    )

    assert result.ok
    assert result.why_recommendation == parsed.why_recommendation
    assert result.outreach_draft == parsed.outreach_draft
    assert "Draft only" not in result.outreach_draft
    assert "Human review required before sending" not in result.outreach_draft
    assert "GrowthLoop team" in result.outreach_draft


def test_mocked_outreach_only_refinement_parses():
    parsed = OutreachRefinement(outreach_draft="A refined draft.")

    class Responses:
        def parse(self, **kwargs):
            assert kwargs["text_format"] is OutreachRefinement
            return SimpleNamespace(output_parsed=parsed)

    result = refine_outreach_draft(
        {"selected_round_id": "round-a", "deterministic_outreach_draft": "Template"},
        config=AIConfig("test-key", "test-model", public_demo_mode=False),
        client=SimpleNamespace(responses=Responses()),
    )

    assert result.ok
    assert result.outreach_draft == "A refined draft."


def test_prompt_input_includes_operational_personalization_signals():
    payload = build_model_input(
        {
            "selected_round_id": "round-a",
            "selected_round_question": "Question?",
            "audience_type": "external",
            "physician_display_name": "Dr. Example",
            "practice_setting": "Private practice",
            "relevant_expertise_signals": "Endovascular",
            "missing_perspective_signal": "May add a missing perspective",
            "peer_connection_signal": "Shared fellowship network",
            "ignored_internal_field": "do not include",
        }
    )

    assert "Private practice" in payload
    assert "May add a missing perspective" in payload
    assert "Shared fellowship network" in payload
    assert "ignored_internal_field" not in payload


def test_outreach_model_input_can_exclude_peer_network_signals():
    payload = build_model_input(
        {
            "selected_round_id": "round-a",
            "audience_type": "external",
            "practice_setting": "Private practice",
            "relevant_expertise_signals": "AVM; Endovascular",
            "missing_perspective_signal": "May add a missing perspective",
            "peer_connection_signal": "Shared fellowship network",
        },
        include_peer_signal=False,
    )

    assert "Private practice" in payload
    assert "May add a missing perspective" in payload
    assert "Shared fellowship network" not in payload
    assert "peer_connection_signal" not in payload


def test_structured_output_parse_failure_falls_back():
    class Responses:
        def parse(self, **_kwargs):
            return SimpleNamespace(output_parsed=None)

    result = refine_external_prospect(
        {"selected_round_id": "round-a"},
        config=AIConfig("test-key", "test-model", public_demo_mode=False),
        client=SimpleNamespace(responses=Responses()),
    )

    assert not result.ok
    assert result.status == LIVE_UNAVAILABLE_STATUS


def test_status_and_cache_keys_are_round_specific():
    assert (
        get_connection_status(LIVE_MODE, config=AIConfig("test-key", "test-model", public_demo_mode=False))
        == "Live AI configured"
    )
    first = refinement_cache_key("round-a", "phy-1", "external")
    second = refinement_cache_key("round-b", "phy-1", "external")

    assert first != second
    assert "round-a" in first
