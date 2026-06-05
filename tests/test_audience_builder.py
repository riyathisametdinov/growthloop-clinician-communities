import pytest

from src.audience_builder import (
    DEFAULT_AUDIENCE_WEIGHTS,
    build_audience,
    score_external_prospects,
    score_from_components,
    valid_weights,
)
from src.data_generation import generate_members, generate_prospects
from src.round_planning import DEFAULT_ROUND_TITLE, get_round_ideas


def test_default_round_builds_complete_audience():
    members = generate_members()
    prospects = generate_prospects()
    round_idea = next(r for r in get_round_ideas("Cerebrovascular") if r["round_title"] == DEFAULT_ROUND_TITLE)
    audience = build_audience(members, prospects, "Cerebrovascular", round_idea)
    assert not audience["anchors"].empty
    assert not audience["lapsed"].empty
    assert not audience["external"].empty
    assert "why_this_physician" in audience["external"].columns


def test_prospect_scoring_changes_by_round():
    prospects = generate_prospects()
    members = generate_members()
    anchors = members[(members["subspecialty"] == "Cerebrovascular") & (members["contributions_last_4"] >= 1)].head(4)
    vascular = dict(get_round_ideas("Cerebrovascular")[0], subspecialty="Cerebrovascular")
    tumor = dict(get_round_ideas("Neuro-oncology")[0], subspecialty="Neuro-oncology")
    vascular_scores = score_external_prospects(prospects, vascular, anchors, limit=60)
    tumor_scores = score_external_prospects(prospects, tumor, anchors, limit=60)
    merged = vascular_scores[["prospect_id", "recommendation_score"]].merge(
        tumor_scores[["prospect_id", "recommendation_score"]],
        on="prospect_id",
        suffixes=("_vascular", "_tumor"),
    )
    assert (merged["recommendation_score_vascular"] != merged["recommendation_score_tumor"]).any()


def test_cerebrovascular_round_switch_changes_targeting_signals():
    members = generate_members()
    prospects = generate_prospects()
    aneurysm_round, _bypass_round, avm_round = get_round_ideas("Cerebrovascular")
    aneurysm_audience = build_audience(members, prospects, "Cerebrovascular", aneurysm_round)
    avm_audience = build_audience(members, prospects, "Cerebrovascular", avm_round)

    aneurysm_signals = " ".join(aneurysm_audience["anchors"]["topic_overlap_labels"].head(3))
    avm_signals = " ".join(avm_audience["anchors"]["topic_overlap_labels"].head(3))

    assert "Aneurysm" in aneurysm_signals
    assert "AVM" in avm_signals
    assert list(aneurysm_audience["anchors"]["physician_id"].head(3)) != list(
        avm_audience["anchors"]["physician_id"].head(3)
    )


def test_cerebrovascular_prospect_ranking_changes_by_round():
    members = generate_members()
    prospects = generate_prospects()
    aneurysm_round, _bypass_round, avm_round = get_round_ideas("Cerebrovascular")
    aneurysm_audience = build_audience(members, prospects, "Cerebrovascular", aneurysm_round)
    avm_audience = build_audience(members, prospects, "Cerebrovascular", avm_round)

    assert list(aneurysm_audience["external"]["prospect_id"].head(4)) != list(
        avm_audience["external"]["prospect_id"].head(4)
    )


def test_visible_scores_stay_within_zero_to_one_hundred():
    members = generate_members()
    prospects = generate_prospects()
    for round_idea in get_round_ideas("Cerebrovascular"):
        audience = build_audience(members, prospects, "Cerebrovascular", round_idea)
        for segment in audience.values():
            assert segment["recommendation_score"].between(0, 100).all()


def test_avm_displayed_anchor_scores_do_not_all_saturate_at_one_hundred():
    members = generate_members()
    prospects = generate_prospects()
    avm_round = get_round_ideas("Cerebrovascular")[2]
    audience = build_audience(members, prospects, "Cerebrovascular", avm_round)
    displayed_scores = audience["anchors"]["recommendation_score"].head(3).tolist()

    assert all(0 <= score <= 100 for score in displayed_scores)
    assert len(set(displayed_scores)) > 1


def test_avm_displayed_lapsed_scores_do_not_all_saturate_at_one_hundred():
    members = generate_members()
    prospects = generate_prospects()
    avm_round = get_round_ideas("Cerebrovascular")[2]
    audience = build_audience(members, prospects, "Cerebrovascular", avm_round)
    displayed_scores = audience["lapsed"]["recommendation_score"].head(3).tolist()

    assert all(0 <= score <= 100 for score in displayed_scores)
    assert len(set(displayed_scores)) > 1


def test_audience_rankings_are_deterministic():
    members = generate_members()
    prospects = generate_prospects()
    avm_round = get_round_ideas("Cerebrovascular")[2]
    first = build_audience(members, prospects, "Cerebrovascular", avm_round)
    second = build_audience(members, prospects, "Cerebrovascular", avm_round)

    assert first["anchors"]["physician_id"].tolist() == second["anchors"]["physician_id"].tolist()
    assert first["lapsed"]["physician_id"].tolist() == second["lapsed"]["physician_id"].tolist()
    assert first["external"]["prospect_id"].tolist() == second["external"]["prospect_id"].tolist()


def test_scores_are_weighted_sums_not_top_candidate_normalization():
    members = generate_members()
    prospects = generate_prospects()
    avm_round = get_round_ideas("Cerebrovascular")[2]
    audience = build_audience(members, prospects, "Cerebrovascular", avm_round)
    row = audience["anchors"].iloc[0]
    expected = score_from_components(row["score_components"], DEFAULT_AUDIENCE_WEIGHTS["anchor"])

    assert row["recommendation_score"] == expected
    assert row["recommendation_score"] < 100


def test_changing_weights_can_change_rankings():
    members = generate_members()
    prospects = generate_prospects()
    avm_round = get_round_ideas("Cerebrovascular")[2]
    default_audience = build_audience(members, prospects, "Cerebrovascular", avm_round)
    expertise_only = {
        **DEFAULT_AUDIENCE_WEIGHTS,
        "anchor": {
            "Topic expertise overlap": 100,
            "Recent activity": 0,
            "Prior meaningful contributions": 0,
            "Adds a useful perspective or practice setting": 0,
        },
    }
    weighted_audience = build_audience(members, prospects, "Cerebrovascular", avm_round, expertise_only)

    assert default_audience["anchors"]["physician_id"].head(6).tolist() != weighted_audience["anchors"][
        "physician_id"
    ].head(6).tolist()


def test_invalid_weights_are_rejected():
    assert not valid_weights({"A": 50, "B": 40})
    with pytest.raises(ValueError):
        score_from_components({"A": 100, "B": 100}, {"A": 50, "B": 40})


def test_default_weight_reset_values_are_available():
    assert DEFAULT_AUDIENCE_WEIGHTS["anchor"] == {
        "Topic expertise overlap": 40,
        "Recent activity": 25,
        "Prior meaningful contributions": 25,
        "Adds a useful perspective or practice setting": 10,
    }
