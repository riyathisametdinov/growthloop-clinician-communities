"""Deterministic quarterly growth simulation utilities."""

from __future__ import annotations

import pandas as pd

ROUND_FORMATS = [
    "Focused gray-zone decision",
    "Case comparison",
    "Decision framework discussion",
    "Panel prompt",
    "Broad research roundup",
]

DEFAULT_INVITE_CONVERSION = 0.20
DEFAULT_RETENTION_AMONG_CONVERTED = 0.40
CURRENT_COMMUNITY_SIZE = 250


def cap_rate(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def project_growth(
    rounds_per_quarter: int,
    external_invites_per_round: int,
    invite_conversion: float,
    four_week_retention: float,
) -> dict[str, float]:
    conversion = cap_rate(invite_conversion)
    retention = cap_rate(four_week_retention)
    new_registrations_per_round = external_invites_per_round * conversion
    new_registrations_per_quarter = rounds_per_quarter * new_registrations_per_round
    retained_per_round = new_registrations_per_round * retention
    retained_per_quarter = new_registrations_per_quarter * retention
    return {
        "quarterly_external_invitations": float(rounds_per_quarter * external_invites_per_round),
        "external_contributors_per_round": new_registrations_per_round,
        "new_registrations_per_round": new_registrations_per_round,
        "new_registrations_per_quarter": new_registrations_per_quarter,
        "retained_additions_per_round": retained_per_round,
        "retained_additions_per_quarter": retained_per_quarter,
    }


def weekly_registration_equivalent(new_registrations_per_quarter: float, community_size: int = CURRENT_COMMUNITY_SIZE) -> float:
    if community_size <= 0:
        return 0.0
    return (1 + max(0.0, float(new_registrations_per_quarter)) / community_size) ** (1 / 13) - 1


def scenario_projection(
    rounds_per_quarter: int,
    external_invites_per_round: int,
    invite_conversion: float,
    four_week_retention: float,
) -> pd.DataFrame:
    rows = []
    for name, multiplier in [("Conservative", 0.8), ("Base case", 1.0), ("Upside", 1.2)]:
        conversion = cap_rate(invite_conversion * multiplier)
        retention = cap_rate(four_week_retention * multiplier)
        projection = project_growth(rounds_per_quarter, external_invites_per_round, conversion, retention)
        rows.append(
            {
                "Scenario": name,
                "Invite conversion": conversion,
                "Four-week retention": retention,
                "Expected retained additions per quarter": projection["retained_additions_per_quarter"],
            }
        )
    return pd.DataFrame(rows)


def discussion_density_label(anchor_participation: float) -> tuple[str, str]:
    rate = cap_rate(anchor_participation)
    if rate >= 0.60:
        return "Healthy discussion density", "#2b7a78"
    if rate >= 0.35:
        return "Monitor discussion density", "#9b9b91"
    return "Risk of insufficient discussion density", "#d99a8f"


def historical_format_baseline(rounds: pd.DataFrame, round_format: str) -> dict[str, float | int | bool]:
    subset = rounds[rounds["round_format"] == round_format].copy()
    if subset.empty:
        return {
            "has_baseline": False,
            "experiments": 0,
            "invite_conversion": DEFAULT_INVITE_CONVERSION,
            "retention_among_converted": DEFAULT_RETENTION_AMONG_CONVERTED,
            "retention_is_estimated": False,
            "retained_invite_yield": DEFAULT_INVITE_CONVERSION * DEFAULT_RETENTION_AMONG_CONVERTED,
        }
    total_invites = float(subset["external_invites_sent"].sum())
    retained = float(subset["four_week_retained_invited_users"].sum())
    converted = float((subset["external_invites_sent"] * subset["external_invite_conversion"]).sum())
    weighted_conversion = converted / total_invites if total_invites else DEFAULT_INVITE_CONVERSION
    retention_among_converted = (
        retained / converted
        if converted
        else DEFAULT_RETENTION_AMONG_CONVERTED
    )
    retained_yield = retained / total_invites if total_invites else weighted_conversion * retention_among_converted
    return {
        "has_baseline": True,
        "experiments": int(len(subset)),
        "invite_conversion": weighted_conversion,
        "retention_among_converted": cap_rate(retention_among_converted),
        "retention_is_estimated": True,
        "retained_invite_yield": retained_yield,
    }


def baseline_slider_defaults(rounds: pd.DataFrame, round_format: str) -> dict[str, int]:
    baseline = historical_format_baseline(rounds, round_format)
    return {
        "invite_conversion_pct": int(round(float(baseline["invite_conversion"]) * 100)),
        "retention_among_converted_pct": int(round(float(baseline["retention_among_converted"]) * 100)),
    }
