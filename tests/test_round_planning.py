from src.round_planning import classify_experiment_fit, get_round_ideas, round_fit_rubric


def test_round_fit_rubric_is_qualitative_and_auditable():
    round_idea = get_round_ideas("Cerebrovascular")[0]
    rubric = round_fit_rubric(round_idea)

    assert "Directional member interest" in rubric
    assert "Recurring clinical relevance" in rubric
    assert "Relevant contributors available" in rubric
    assert "Variation across institutions or practice settings" in rubric
    assert classify_experiment_fit(rubric) == "High fit"
    assert not any("/100" in value for value in rubric.values())


def test_round_switching_changes_rubric_details():
    aneurysm_round, _bypass_round, avm_round = get_round_ideas("Cerebrovascular")

    assert round_fit_rubric(aneurysm_round) != round_fit_rubric(avm_round)
