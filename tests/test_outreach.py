from src.outreach import generate_outreach_draft
from src.round_planning import get_round_ideas


def test_outreach_contains_review_label_and_round_context():
    round_idea = get_round_ideas("Cerebrovascular")[0]
    physician = {
        "name": "Dr. Synthetic Example",
        "expertise_tags": "aneurysm; endovascular",
    }
    draft = generate_outreach_draft(physician, round_idea, "external")
    assert "Draft only. Human review required before sending." in draft
    assert "Best,\nGrowthLoop team" in draft
    assert "R" + "oon" not in draft
    assert round_idea["round_title"] in draft
    assert "aneurysm" in draft.lower()
    assert "endovascular" in draft.lower()
    assert "synthetic profile" not in draft


def test_avm_outreach_uses_selected_round_context_not_stale_aneurysm_copy():
    avm_round = get_round_ideas("Cerebrovascular")[2]
    physician = {
        "name": "Dr. Synthetic Example 12",
        "subspecialty": "Cerebrovascular",
        "expertise_tags": "AVM; vascular malformation; endovascular",
    }
    draft = generate_outreach_draft(physician, avm_round, "anchor")
    assert "AVM" in draft
    assert "AVMs" in draft
    assert "vascular malformations" in draft or "endovascular approaches" in draft
    assert "experience with AVM and Endovascular" not in draft
    assert "aneurysm expertise" not in draft.lower()
    assert "aneurysm management" not in draft.lower()


def test_natural_expertise_phrasing_applies_to_all_outreach_types():
    bypass_round = get_round_ideas("Cerebrovascular")[1]
    physician = {
        "name": "Dr. Synthetic Example 12",
        "subspecialty": "Cerebrovascular",
        "expertise_tags": "bypass; endovascular; revascularization",
    }

    for audience_type in ["anchor", "lapsed", "external"]:
        draft = generate_outreach_draft(physician, bypass_round, audience_type)
        assert "bypass techniques" in draft
        assert "endovascular approaches" in draft
        assert "experience with Bypass and Endovascular" not in draft


def test_external_template_draft_does_not_include_peer_network_language():
    avm_round = get_round_ideas("Cerebrovascular")[2]
    physician = {
        "name": "Dr. Synthetic Example 12",
        "subspecialty": "Cerebrovascular",
        "expertise_tags": "AVM; endovascular",
        "possible_peer_connection": "Shared fellowship network",
    }

    draft = generate_outreach_draft(physician, avm_round, "external")

    assert "shared fellowship network" not in draft.lower()
    assert "peer connection" not in draft.lower()
    assert "GrowthLoop team" in draft
    assert "R" + "oon" not in draft
