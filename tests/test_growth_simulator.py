import pandas as pd

from src.data_generation import generate_historical_rounds
from src.growth_simulator import (
    CURRENT_COMMUNITY_SIZE,
    baseline_slider_defaults,
    discussion_density_label,
    historical_format_baseline,
    project_growth,
    scenario_projection,
    weekly_registration_equivalent,
)


def test_base_quarterly_projection_formula():
    projection = project_growth(12, 18, 0.24, 0.45)
    assert projection["quarterly_external_invitations"] == 216
    assert round(projection["external_contributors_per_round"], 1) == 4.3
    assert round(projection["new_registrations_per_quarter"], 1) == 51.8
    assert round(projection["retained_additions_per_quarter"], 1) == 23.3


def test_registrations_and_retained_additions_are_separate_funnel_steps():
    projection = project_growth(12, 18, 0.20, 0.40)
    assert projection["new_registrations_per_quarter"] == 43.2
    assert round(projection["retained_additions_per_quarter"], 1) == 17.3
    assert projection["retained_additions_per_quarter"] == projection["new_registrations_per_quarter"] * 0.40


def test_target_bridge_uses_registrations_not_retained_additions():
    projection = project_growth(12, 18, 0.20, 0.40)
    from_registrations = weekly_registration_equivalent(projection["new_registrations_per_quarter"], CURRENT_COMMUNITY_SIZE)
    from_retained = weekly_registration_equivalent(projection["retained_additions_per_quarter"], CURRENT_COMMUNITY_SIZE)

    assert round(from_registrations, 4) == round((1 + 43.2 / 250) ** (1 / 13) - 1, 4)
    assert from_registrations != from_retained


def test_zero_conversion_behavior():
    projection = project_growth(12, 18, 0, 0.45)
    assert projection["external_contributors_per_round"] == 0
    assert projection["retained_additions_per_quarter"] == 0


def test_zero_retention_behavior():
    projection = project_growth(12, 18, 0.24, 0)
    assert projection["external_contributors_per_round"] > 0
    assert projection["new_registrations_per_quarter"] > 0
    assert projection["retained_additions_per_quarter"] == 0


def test_scenario_calculations_and_rate_caps():
    scenarios = scenario_projection(10, 40, 0.9, 0.95)
    assert round(scenarios.loc[0, "Invite conversion"], 2) == 0.72
    assert scenarios.loc[1, "Invite conversion"] == 0.9
    assert scenarios.loc[2, "Invite conversion"] == 1.0
    assert scenarios.loc[2, "Four-week retention"] == 1.0
    assert scenarios["Expected retained additions per quarter"].is_monotonic_increasing


def test_discussion_density_thresholds():
    assert discussion_density_label(0.60)[0] == "Healthy discussion density"
    assert discussion_density_label(0.35)[0] == "Monitor discussion density"
    assert discussion_density_label(0.34)[0] == "Risk of insufficient discussion density"


def test_historical_format_baseline_for_existing_format():
    rounds = generate_historical_rounds()
    baseline = historical_format_baseline(rounds, "Focused gray-zone decision")
    assert baseline["has_baseline"]
    assert baseline["experiments"] == 4
    assert round(baseline["invite_conversion"], 3) == 0.220
    assert round(baseline["retention_among_converted"], 3) == 0.910
    assert round(baseline["retained_invite_yield"], 3) == 0.200
    assert baseline["retention_among_converted"] != baseline["retained_invite_yield"]


def test_historical_format_baseline_for_missing_format_uses_defaults():
    rounds = pd.DataFrame(
        columns=[
            "round_format",
            "external_invites_sent",
            "external_invite_conversion",
            "four_week_retained_invited_users",
        ]
    )
    baseline = historical_format_baseline(rounds, "Focused gray-zone decision")
    assert not baseline["has_baseline"]
    assert baseline["invite_conversion"] == 0.20
    assert baseline["retention_among_converted"] == 0.40
    assert round(baseline["retained_invite_yield"], 2) == 0.08


def test_baseline_slider_defaults_use_retention_among_converted_not_yield():
    rounds = generate_historical_rounds()
    defaults = baseline_slider_defaults(rounds, "Focused gray-zone decision")
    baseline = historical_format_baseline(rounds, "Focused gray-zone decision")
    assert defaults["invite_conversion_pct"] == 22
    assert defaults["retention_among_converted_pct"] == 91
    assert defaults["retention_among_converted_pct"] != round(baseline["retained_invite_yield"] * 100)
