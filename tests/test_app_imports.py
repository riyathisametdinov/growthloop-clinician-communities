import importlib

from src.ai_helpers import AIResult, refinement_cache_key
from streamlit.testing.v1 import AppTest


def test_app_imports_required_runtime_symbols():
    app = importlib.import_module("app")

    assert callable(app.build_audience)
    assert callable(app.display_name)
    assert callable(app.format_tags)
    assert callable(app.parse_tags)


def test_app_startup_makes_no_api_call(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-token-not-real")
    ai_helpers = importlib.import_module("src.ai_helpers")

    class ExplodingOpenAI:
        def __init__(self, *_args, **_kwargs):
            raise AssertionError("OpenAI client should not be created on startup")

    monkeypatch.setattr(ai_helpers, "OpenAI", ExplodingOpenAI)
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)

    assert len(app_test.exception) == 0


def test_api_key_is_not_displayed_on_startup(monkeypatch):
    secret = "test-token-should-not-render"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)

    page_text = "\n".join(str(element.value) for element in app_test.markdown)
    assert secret not in page_text


def test_public_mode_hides_live_ai_generation_controls():
    key = refinement_cache_key("cerebrovascular_aneurysm_threshold", "PRO-0014", "external")
    app_test = AppTest.from_file("app.py")
    app_test.session_state["ai_refinements"] = {
        key: AIResult(
            ok=True,
            status="Live AI connected",
            why_recommendation="Adds a relevant perspective.",
            outreach_draft="Hi Dr. Example,\n\nA concise draft.\n\nBest,\nGrowthLoop team",
        )
    }
    app_test.run(timeout=10)

    labels = [button.label for button in app_test.button]
    page_text = "\n".join(str(element.value) for element in list(app_test.markdown) + list(app_test.info))
    assert "Live AI refinement is disabled in the public portfolio demo." in page_text
    assert "Generate AI-assisted refinement" not in labels
    assert "Regenerate AI-assisted refinement" not in labels
    assert "Refine draft with AI" not in labels


def test_public_branding_disclaimer_and_templates_are_visible():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    page_text = "\n".join(
        [str(element.value) for element in app_test.title]
        + [str(element.value) for element in app_test.markdown]
        + [str(element.value) for element in app_test.caption]
        + [str(element.value) for element in app_test.text]
        + [str(element.value) for element in app_test.info]
    )

    assert "GrowthLoop for Clinician Communities" in page_text
    assert "A transparent growth-operations copilot for clinician communities." in page_text
    assert "Independent portfolio project. Synthetic data only. Not affiliated with any healthcare company." in page_text
    assert "Draft only. Human review required before sending." in page_text
    assert "GrowthLoop team" in page_text
    assert "R" + "oon" not in page_text


def test_local_mode_preserves_explicit_live_ai_buttons(monkeypatch):
    monkeypatch.setenv("PUBLIC_DEMO_MODE", "false")
    key = refinement_cache_key("cerebrovascular_aneurysm_threshold", "PRO-0014", "external")
    app_test = AppTest.from_file("app.py")
    app_test.session_state["ai_refinements"] = {
        key: AIResult(
            ok=True,
            status="Live AI connected",
            why_recommendation="Adds a relevant perspective.",
            outreach_draft="Hi Dr. Example,\n\nA concise draft.\n\nBest,\nGrowthLoop team",
        )
    }
    app_test.run(timeout=10)

    labels = [button.label for button in app_test.button]
    assert "Regenerate AI-assisted refinement" in labels
    assert "Generate AI-assisted refinement" in labels


def test_outreach_context_excludes_peer_signal_for_external_draft():
    app = importlib.import_module("app")
    context = app.outreach_ai_context(
        {
            "name": "Dr. Example 1",
            "subspecialty": "Cerebrovascular",
            "institution": "Example Hospital",
            "practice_setting": "Private practice",
            "topic_overlap_labels": "AVM; Endovascular",
            "signals": {
                "missing_perspective": True,
                "possible_peer_connection": "Shared fellowship network",
            },
            "why_this_physician": "Peer signal: Shared fellowship network",
        },
        {"round_id": "round-a", "round_title": "What makes an AVM case appropriate?", "subspecialty": "Cerebrovascular"},
        "external",
        "Hi Dr. Example,\n\nTemplate.\n\nBest,\nGrowthLoop team",
    )

    assert "peer_connection_signal" not in context
    assert "deterministic_explanation" not in context
    assert context["missing_perspective_signal"]


def test_simulator_format_change_does_not_overwrite_manual_slider_values():
    app_test = AppTest.from_file("app.py")
    app_test.session_state["sim_invite_conversion_pct"] = 33
    app_test.session_state["sim_retention_pct"] = 44
    app_test.run(timeout=10)

    format_select = [select for select in app_test.selectbox if select.label == "Round format to simulate"][0]
    format_select.set_value("Case comparison")
    app_test.run(timeout=10)

    assert app_test.session_state["sim_invite_conversion_pct"] == 33
    assert app_test.session_state["sim_retention_pct"] == 44


def test_simulator_load_baseline_button_updates_slider_values():
    app_test = AppTest.from_file("app.py")
    app_test.session_state["sim_invite_conversion_pct"] = 33
    app_test.session_state["sim_retention_pct"] = 44
    app_test.run(timeout=10)

    button = [button for button in app_test.button if button.label == "Load selected-format baseline"][0]
    button.click()
    app_test.run(timeout=10)

    assert app_test.session_state["sim_invite_conversion_pct"] == 22
    assert app_test.session_state["sim_retention_pct"] == 91


def test_simulator_copy_caveat_is_visible():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    captions = "\n".join(str(caption.value) for caption in app_test.caption)

    assert "Synthetic baseline estimates may be volatile in small samples." in captions


def test_plan_round_uses_rubric_without_relative_index():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    page_text = "\n".join(
        [str(element.value) for element in app_test.markdown]
        + [str(element.value) for element in app_test.caption]
        + [metric.label for metric in app_test.metric]
        + [expander.label for expander in app_test.expander]
    )

    assert "Relative index:" not in page_text
    assert "Relative experiment fit" not in page_text
    assert "Experiment fit" in page_text
    assert "Fit is a directional operational signal based on member interest" in page_text
    assert "Candidate themes are synthesized from member surveys, engagement patterns, and physician-advisor input" in page_text
    assert "How experiment fit is assessed" in page_text


def test_audience_scoring_audit_ui_is_visible():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    expander_labels = [expander.label for expander in app_test.expander]
    tab_labels = [tab.label for tab in app_test.tabs]
    markdown = "\n".join(str(element.value) for element in app_test.markdown)

    assert "Scoring assumptions · illustrative and editable" in expander_labels
    assert "Anchor contributors" in tab_labels
    assert "Lapsed members" in tab_labels
    assert "External prospects" in tab_labels
    assert "Why this contributor?" in expander_labels
    assert "Why reactivate this member?" in expander_labels
    assert "Why this physician?" in expander_labels
    assert "Applied formula" in markdown
    assert "Round fit = 40% expertise overlap" in markdown
    assert "Invitation fit = 35% expertise overlap" in markdown


def test_profile_card_scores_are_rounded_but_audit_keeps_decimals():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)

    fit_metrics = [
        metric.value
        for metric in app_test.metric
        if metric.label in {"Round fit", "Reactivation fit", "Invitation fit"}
    ]
    audit_text = "\n".join(str(element.value) for element in app_test.text)

    assert fit_metrics
    assert all(value.isdigit() for value in fit_metrics)
    assert ".0 pts" in audit_text or ".8 pts" in audit_text
    assert "/ 100" in "\n".join(str(element.value) for element in app_test.markdown)


def test_peer_nomination_builder_is_optional():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)

    checkbox = [box for box in app_test.checkbox if box.label == "Include an optional peer-nomination follow-up"][0]
    assert "Optional follow-up draft" not in [area.label for area in app_test.text_area]

    checkbox.check()
    app_test.run(timeout=10)

    areas = [area for area in app_test.text_area if area.label == "Optional follow-up draft"]
    assert areas
    assert "No obligation at all." in areas[0].value
    assert not any(button.label.lower().startswith("send") for button in app_test.button)


def test_simulator_three_kpis_target_bridge_and_consolidated_notes():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    metric_labels = [metric.label for metric in app_test.metric]
    markdown = "\n".join(str(element.value) for element in app_test.markdown)
    expander_labels = [expander.label for expander in app_test.expander]

    assert "Use a transparent planning model to estimate direct registrations, durable retained additions" in markdown
    assert "Quarterly external invitations" in metric_labels
    assert "Expected new registrations per quarter" in metric_labels
    assert "Expected four-week retained additions per quarter" in markdown
    assert "Expected external contributors per Round" not in metric_labels
    assert "Expected four-week retained additions per Round" not in metric_labels
    assert "Contribution to the illustrative portfolio-level growth objective" in markdown
    assert "Referral lift is intentionally not modeled" in markdown
    assert "The 6% WoW objective is portfolio-level and requires additional validated formats" in markdown
    assert "peer referrals, and sequential expansion. Reactivation supports engagement quality" in markdown
    assert "requires additional validated formats,\nreactivation, peer referrals" not in markdown
    assert "one validated loop achieves" not in markdown.lower()
    assert "referral multiplier" not in markdown.lower()
    assert "Model notes and limitations" in expander_labels
    assert markdown.count("Finite-market caveat") == 0


def _number_input_by_key(app_test, key):
    return next(number for number in app_test.number_input if number.key == key)


def _button_by_key(app_test, key):
    return next(button for button in app_test.button if button.key == key)


def _caption_text(app_test):
    return "\n".join(str(caption.value) for caption in app_test.caption)


def _markdown_text(app_test):
    return "\n".join(str(element.value) for element in app_test.markdown)


def test_invalid_weight_edits_do_not_change_applied_formula_or_rankings():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    original_metrics = [
        metric.value
        for metric in app_test.metric
        if metric.label == "Round fit"
    ]
    original_formula_text = _markdown_text(app_test)

    _number_input_by_key(app_test, "weight_anchor_Recent activity_0").set_value(40)
    app_test.run(timeout=10)
    assert "Current edited total: 115%" in _caption_text(app_test)

    _button_by_key(app_test, "apply_weights_anchor").click()
    app_test.run(timeout=10)
    edited_metrics = [
        metric.value
        for metric in app_test.metric
        if metric.label == "Round fit"
    ]

    assert "Weights must sum to 100%. Previous valid weights remain applied." in [
        warning.value for warning in app_test.warning
    ]
    assert app_test.session_state["audience_weight_editors"]["anchor"]["Recent activity"] == 40
    assert app_test.session_state["audience_weights"]["anchor"]["Recent activity"] == 25
    assert edited_metrics == original_metrics
    assert "Round fit = 40% expertise overlap + 25% recent activity" in original_formula_text
    assert "Round fit = 40% expertise overlap + 25% recent activity" in _markdown_text(app_test)
    assert "40% recent activity" not in _markdown_text(app_test)


def test_valid_weight_apply_updates_applied_weights_and_rankings():
    app_test = AppTest.from_file("app.py")
    app_test.run(timeout=10)
    original_metrics = [
        metric.value
        for metric in app_test.metric
        if metric.label == "Round fit"
    ]

    valid_updates = {
        "weight_anchor_Topic expertise overlap_0": 100,
        "weight_anchor_Recent activity_0": 0,
        "weight_anchor_Prior meaningful contributions_0": 0,
        "weight_anchor_Adds a useful perspective or practice setting_0": 0,
    }
    for key, value in valid_updates.items():
        _number_input_by_key(app_test, key).set_value(value)
    app_test.run(timeout=10)
    assert "Current edited total: 100%" in _caption_text(app_test)

    _button_by_key(app_test, "apply_weights_anchor").click()
    app_test.run(timeout=10)
    updated_metrics = [
        metric.value
        for metric in app_test.metric
        if metric.label == "Round fit"
    ]

    assert app_test.session_state["audience_weights"]["anchor"]["Topic expertise overlap"] == 100
    assert "Round fit = 100% expertise overlap + 0% recent activity" in _markdown_text(app_test)
    assert updated_metrics != original_metrics


def test_reset_default_weights_syncs_visible_inputs_for_all_segments():
    segments = {
        "anchor": {
            "edit_key": "weight_anchor_Recent activity_0",
            "edit_value": 40,
            "reset_key": "reset_weights_anchor",
            "expected": {
                "Topic expertise overlap": 40,
                "Recent activity": 25,
                "Prior meaningful contributions": 25,
                "Adds a useful perspective or practice setting": 10,
            },
        },
        "lapsed": {
            "edit_key": "weight_lapsed_Survey interest_0",
            "edit_value": 40,
            "reset_key": "reset_weights_lapsed",
            "expected": {
                "Topic expertise overlap": 40,
                "Prior engagement with relevant discussions": 25,
                "Recency of lapse": 20,
                "Survey interest": 15,
            },
        },
        "external": {
            "edit_key": "weight_external_Possible peer connection_0",
            "edit_value": 30,
            "reset_key": "reset_weights_external",
            "expected": {
                "Topic expertise overlap": 35,
                "Subspecialty match": 25,
                "Adds a missing practice-setting perspective": 20,
                "Institution diversity": 10,
                "Possible peer connection": 10,
            },
        },
    }
    for segment, config in segments.items():
        app_test = AppTest.from_file("app.py")
        app_test.run(timeout=10)
        _number_input_by_key(app_test, config["edit_key"]).set_value(config["edit_value"])
        app_test.run(timeout=10)
        assert "Current edited total: 100%" not in _caption_text(app_test).splitlines()[0:1] or segment != "anchor"
        _button_by_key(app_test, config["reset_key"]).click()
        app_test.run(timeout=10)

        assert app_test.session_state["audience_weights"][segment] == config["expected"]
        assert app_test.session_state["audience_weight_editors"][segment] == config["expected"]
        assert "Weights must sum to 100%" not in [warning.value for warning in app_test.warning]
        assert "Current edited total: 100%" in _caption_text(app_test)
        for factor, value in config["expected"].items():
            matching = [
                number
                for number in app_test.number_input
                if number.key.startswith(f"weight_{segment}_{factor}_")
            ]
            assert matching
            assert matching[0].value == value
