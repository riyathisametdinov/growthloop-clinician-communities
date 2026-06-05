"""Candidate community Round planning content."""

SUBSPECIALTIES = [
    "Cerebrovascular",
    "Neuro-oncology",
    "Spine",
    "Pediatric",
    "Functional",
    "Trauma",
    "Peripheral nerve",
    "Skull base",
]

DEFAULT_ROUND_TITLE = "When should an incidental unruptured aneurysm be treated rather than monitored?"

ROUND_IDEAS = {
    "Cerebrovascular": [
        {
            "round_id": "cerebrovascular_aneurysm_threshold",
            "short_label": "Incidental aneurysm: treat or monitor?",
            "round_title": DEFAULT_ROUND_TITLE,
            "clinical_decision_theme": "Aneurysm management",
            "round_format": "Focused gray-zone decision",
            "rationale": "A recurring decision point with meaningful variation across centers and practice settings.",
            "estimated_relevance": 94,
            "relative_fit_label": "High fit",
            "relevant_contributors": 11,
            "fit_factors": ["survey interest", "recurring clinical decision", "contributor availability", "variation across institutions"],
            "expertise_tags": ["aneurysm", "monitoring threshold", "endovascular", "intervention selection"],
            "hypothesis": "A focused aneurysm threshold question will drive higher repeat opens and reactivation among cerebrovascular members than broader research-oriented discussions, while creating a relevant entry point for external experts.",
        },
        {
            "round_id": "cerebrovascular_bypass_endovascular",
            "short_label": "Bypass vs. endovascular approach",
            "round_title": "How are teams deciding between bypass and endovascular approaches for complex occlusive disease?",
            "clinical_decision_theme": "Bypass versus endovascular strategy",
            "round_format": "Case comparison",
            "rationale": "Surfaces variation across institutional approaches while keeping clinical judgment with physicians.",
            "estimated_relevance": 86,
            "relative_fit_label": "High fit",
            "relevant_contributors": 8,
            "fit_factors": ["recurring clinical decision", "contributor availability", "variation across practice settings"],
            "expertise_tags": ["bypass", "occlusive disease", "endovascular", "revascularization"],
            "hypothesis": "Comparing approaches will create useful disagreement and draw contributors back into the discussion.",
        },
        {
            "round_id": "cerebrovascular_avm_staging",
            "short_label": "Staged treatment for AVM",
            "round_title": "What makes an AVM case appropriate for staged treatment?",
            "clinical_decision_theme": "AVM treatment sequencing",
            "round_format": "Decision framework discussion",
            "rationale": "Creates space for surgeons, radiosurgery programs, and endovascular perspectives.",
            "estimated_relevance": 82,
            "relative_fit_label": "Medium fit",
            "relevant_contributors": 6,
            "fit_factors": ["survey interest", "cross-disciplinary relevance", "institutional variation"],
            "expertise_tags": ["AVM", "vascular malformation", "staged treatment", "radiosurgery", "endovascular"],
            "hypothesis": "A sequencing discussion will surface cross-disciplinary expertise and identify additional contributors.",
        },
    ],
    "Neuro-oncology": [
        {
            "round_id": "neuro_oncology_awake_mapping",
            "short_label": "Awake mapping complexity",
            "round_title": "When is awake mapping worth the added operational complexity?",
            "clinical_decision_theme": "Awake mapping",
            "round_format": "Focused gray-zone decision",
            "rationale": "Connects surgical judgment, patient selection, and program resources.",
            "estimated_relevance": 91,
            "relative_fit_label": "High fit",
            "relevant_contributors": 10,
            "fit_factors": ["survey interest", "recurring clinical decision", "contributor availability"],
            "expertise_tags": ["awake mapping", "glioma", "language mapping", "tumor board"],
            "hypothesis": "A practical mapping question will pull in high-intent contributors from academic and hybrid programs.",
        },
        {
            "round_id": "neuro_oncology_repeat_resection",
            "short_label": "Repeat resection for recurrent glioma",
            "round_title": "How are surgeons approaching repeat resection for recurrent glioma?",
            "clinical_decision_theme": "Recurrent glioma",
            "round_format": "Case comparison",
            "rationale": "A common gray-zone topic with clear relevance to retention and peer discussion.",
            "estimated_relevance": 88,
            "relative_fit_label": "High fit",
            "relevant_contributors": 8,
            "fit_factors": ["recurring clinical decision", "contributor availability", "variation across institutions"],
            "expertise_tags": ["glioma", "repeat resection", "tumor board"],
            "hypothesis": "Repeat resection scenarios will generate recurring discussion across tumor programs.",
        },
        {
            "round_id": "neuro_oncology_skull_base_combined",
            "short_label": "Combined approach for skull base tumors",
            "round_title": "Which skull base tumors need a combined approach from the start?",
            "clinical_decision_theme": "Multidisciplinary surgical planning",
            "round_format": "Panel prompt",
            "rationale": "Bridges neuro-oncology and skull base perspectives while keeping physician review central.",
            "estimated_relevance": 77,
            "relative_fit_label": "Medium fit",
            "relevant_contributors": 5,
            "fit_factors": ["adjacent subspecialty relevance", "practice-setting variation"],
            "expertise_tags": ["skull base", "meningioma", "multidisciplinary"],
            "hypothesis": "A combined approach topic will test whether adjacent subspecialty expertise strengthens the Round.",
        },
    ],
}

GENERIC_ROUNDS = [
    {
        "round_id": "generic_peer_discussion",
        "short_label": "Most useful peer discussion",
        "round_title": "Which cases generate the most useful peer discussion in this subspecialty?",
        "clinical_decision_theme": "Recurring gray-zone selection",
        "round_format": "Focused gray-zone decision",
        "rationale": "Starts with practical ambiguity rather than broad education.",
        "estimated_relevance": 72,
        "relative_fit_label": "Medium fit",
        "relevant_contributors": 5,
        "fit_factors": ["survey interest", "recurring ambiguity"],
        "expertise_tags": ["case selection", "practice variation"],
        "hypothesis": "A narrow decision prompt will outperform a broad roundup by giving physicians a specific reason to return.",
    },
    {
        "round_id": "generic_borderline_triggers",
        "short_label": "Borderline-case decision triggers",
        "round_title": "What would change your management plan in a borderline case?",
        "clinical_decision_theme": "Decision triggers",
        "round_format": "Decision framework discussion",
        "rationale": "Asks for judgment signals, not clinical correctness from the system.",
        "estimated_relevance": 69,
        "relative_fit_label": "Medium fit",
        "relevant_contributors": 4,
        "fit_factors": ["recurring clinical decision", "practice variation"],
        "expertise_tags": ["decision framework", "case selection"],
        "hypothesis": "Decision triggers will identify future Round prompts and potential anchor contributors.",
    },
    {
        "round_id": "generic_practice_pressure_test",
        "short_label": "Practice pattern pressure test",
        "round_title": "What recent practice pattern is worth pressure-testing with peers?",
        "clinical_decision_theme": "Practice-pattern change",
        "round_format": "Panel prompt",
        "rationale": "Keeps discussion physician-led and useful for growth planning.",
        "estimated_relevance": 64,
        "relative_fit_label": "Low fit",
        "relevant_contributors": 3,
        "fit_factors": ["peer discussion", "early signal gathering"],
        "expertise_tags": ["practice variation", "peer discussion"],
        "hypothesis": "A peer pressure-test will reveal whether the subspecialty has enough recurring weekly value.",
    },
]


def get_round_ideas(subspecialty: str) -> list[dict]:
    """Return deterministic candidate Rounds for a subspecialty."""
    return ROUND_IDEAS.get(subspecialty, GENERIC_ROUNDS)


def round_fit_rubric(round_idea: dict) -> dict[str, str]:
    """Return a qualitative, deterministic rubric for candidate Round fit.

    The prototype intentionally avoids precise numeric theme scores. These
    rubric values are directional operational signals for growth planning.
    """
    factors = {factor.lower() for factor in round_idea.get("fit_factors", [])}
    contributors = int(round_idea.get("relevant_contributors", 0))
    rationale = str(round_idea.get("rationale", "")).lower()
    title = str(round_idea.get("round_title", "")).lower()

    interest = "Strong" if "survey interest" in factors else "Moderate"
    recurring = (
        "Strong"
        if "recurring clinical decision" in factors or "recurring" in rationale or "when" in title
        else "Moderate"
    )
    if contributors >= 8:
        contributor_signal = f"Strong ({contributors} contributors)"
    elif contributors >= 4:
        contributor_signal = f"Moderate ({contributors} contributors)"
    else:
        contributor_signal = f"Weak ({contributors} contributors)"
    variation = (
        "Strong"
        if any("variation" in factor or "cross" in factor for factor in factors)
        or "variation" in rationale
        else "Moderate"
    )
    return {
        "Directional member interest": interest,
        "Recurring clinical relevance": recurring,
        "Relevant contributors available": contributor_signal,
        "Variation across institutions or practice settings": variation,
    }


def classify_experiment_fit(rubric: dict[str, str]) -> str:
    """Classify qualitative fit using an auditable deterministic rule."""
    values = list(rubric.values())
    strong_count = sum(str(value).startswith("Strong") for value in values)
    weak_count = sum(str(value).startswith("Weak") for value in values)
    contributor_gap = str(rubric["Relevant contributors available"]).startswith("Weak")
    recurring_gap = str(rubric["Recurring clinical relevance"]).startswith("Weak")
    if strong_count >= 3 and not contributor_gap:
        return "High fit"
    if recurring_gap or (contributor_gap and strong_count < 2) or weak_count >= 2:
        return "Low fit"
    return "Medium fit"
