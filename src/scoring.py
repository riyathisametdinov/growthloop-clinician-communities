"""Transparent deterministic scoring and decision logic."""

from __future__ import annotations

import pandas as pd


def _minmax(series: pd.Series) -> pd.Series:
    min_value = series.min()
    max_value = series.max()
    if max_value == min_value:
        return pd.Series([100.0] * len(series), index=series.index)
    return ((series - min_value) / (max_value - min_value)) * 100


def calculate_subspecialty_priority(members: pd.DataFrame, surveys: pd.DataFrame) -> pd.DataFrame:
    grouped = members.groupby("subspecialty")
    summary = grouped.agg(
        total_members=("physician_id", "count"),
        repeat_members=("active_weeks_last_4", lambda s: int((s >= 2).sum())),
        active_contributors=("contributions_last_4", lambda s: int((s >= 1).sum())),
    ).reset_index()
    summary["repeat_weekly_activity"] = summary["repeat_members"] / summary["total_members"]
    summary["active_contributor_rate"] = summary["active_contributors"] / summary["total_members"]

    survey_summary = surveys.groupby("subspecialty").agg(
        survey_responses=("respondent_id", "count"),
        strong_interest=("interest_in_gray_zone_discussions", lambda s: int((s >= 8).sum())),
    ).reset_index()
    survey_summary["survey_demand"] = survey_summary["strong_interest"] / survey_summary["survey_responses"]

    summary = summary.merge(survey_summary, on="subspecialty", how="left").fillna(0)
    summary["repeat_activity_norm"] = _minmax(summary["repeat_weekly_activity"])
    summary["contributor_count_norm"] = _minmax(summary["active_contributors"])
    summary["survey_demand_norm"] = _minmax(summary["survey_demand"])
    summary["priority_score"] = (
        0.40 * summary["repeat_activity_norm"]
        + 0.35 * summary["contributor_count_norm"]
        + 0.25 * summary["survey_demand_norm"]
    ).round(1)
    return summary.sort_values("priority_score", ascending=False).reset_index(drop=True)


def classify_experiment(row: pd.Series | dict) -> tuple[str, str]:
    contribution_rate = float(row["contribution_rate"])
    conversion = float(row["external_invite_conversion"])
    retained = int(row["four_week_retained_invited_users"])
    reactivated = int(row["reactivated_users"])

    if contribution_rate >= 0.24 and (retained >= 3 or reactivated >= 7) and conversion >= 0.18:
        return (
            "Scale",
            "Strong contribution plus meaningful retained invited users or reactivation; repeat this format with targeted invites.",
        )
    if contribution_rate < 0.10 and conversion < 0.08 and retained == 0 and reactivated <= 1:
        return (
            "Stop",
            "Weak contribution, weak invite conversion, and no retained invited users; do not repeat this format as-is.",
        )
    return (
        "Iterate",
        "Mixed signal: some engagement or reactivation, but retention/conversion is not strong enough to scale.",
    )


def add_experiment_decisions(rounds: pd.DataFrame) -> pd.DataFrame:
    output = rounds.copy()
    decisions = output.apply(classify_experiment, axis=1)
    output["decision"] = [decision for decision, _ in decisions]
    output["decision_explanation"] = [explanation for _, explanation in decisions]
    return output


DECISION_RULES_TEXT = (
    "Scale when contribution rate is at least 24%, invite conversion is at least 18%, "
    "and there are either 3+ four-week retained invited users or 7+ reactivated users. "
    "Stop when contribution is below 10%, invite conversion is below 8%, retained invited users are 0, "
    "and reactivated users are 1 or fewer. All other outcomes are Iterate."
)
