from src.data_generation import generate_members, generate_survey_responses
from src.scoring import calculate_subspecialty_priority


def test_priority_scoring_top_subspecialties():
    priorities = calculate_subspecialty_priority(generate_members(), generate_survey_responses())
    top_two = set(priorities.head(2)["subspecialty"])
    assert top_two == {"Cerebrovascular", "Neuro-oncology"}


def test_active_contributor_context_exists():
    priorities = calculate_subspecialty_priority(generate_members(), generate_survey_responses())
    assert "active_contributors" in priorities.columns
    assert "active_contributor_rate" in priorities.columns
    assert priorities["active_contributor_rate"].between(0, 1).all()
    assert priorities["priority_score"].between(0, 100).all()
