from src.data_generation import generate_historical_rounds
from src.scoring import add_experiment_decisions, classify_experiment


def test_experiment_decisions_include_all_classes():
    rounds = add_experiment_decisions(generate_historical_rounds())
    assert {"Scale", "Iterate", "Stop"}.issubset(set(rounds["decision"]))
    assert rounds["decision_explanation"].str.len().min() > 20


def test_threshold_examples():
    scale, _ = classify_experiment(
        {
            "contribution_rate": 0.25,
            "external_invite_conversion": 0.20,
            "four_week_retained_invited_users": 3,
            "reactivated_users": 4,
        }
    )
    stop, _ = classify_experiment(
        {
            "contribution_rate": 0.05,
            "external_invite_conversion": 0.02,
            "four_week_retained_invited_users": 0,
            "reactivated_users": 0,
        }
    )
    assert scale == "Scale"
    assert stop == "Stop"
