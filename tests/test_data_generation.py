import pandas as pd

from src.data_generation import generate_all, generate_members, generate_prospects, generate_survey_responses
from src.round_planning import SUBSPECIALTIES


def test_members_are_deterministic():
    first = generate_members()
    second = generate_members()
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 250


def test_prospects_do_not_store_recommendations():
    prospects = generate_prospects()
    assert len(prospects) == 60
    assert "recommendation_score" not in prospects.columns
    assert "recommendation_reason" not in prospects.columns


def test_survey_coverage():
    surveys = generate_survey_responses()
    counts = surveys.groupby("subspecialty").size()
    assert len(surveys) == 40
    assert set(counts.index) == set(SUBSPECIALTIES)
    assert counts.min() >= 4


def test_generate_all_writes_csvs(tmp_path):
    datasets = generate_all(tmp_path)
    assert set(datasets) == {"members", "prospects", "historical_rounds", "survey_responses"}
    for name in datasets:
        assert (tmp_path / f"{name}.csv").exists()
