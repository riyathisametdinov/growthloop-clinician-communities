"""Deterministic synthetic data for the GrowthLoop public demo."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import random

import pandas as pd

from src.round_planning import SUBSPECIALTIES

SEED = 42
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TODAY = date(2026, 5, 31)

INSTITUTIONS = [
    "Northview Medical Center",
    "Lakefront Neuroscience Institute",
    "Midtown University Hospital",
    "Crescent Health",
    "Summit Regional",
    "Pacific Academic Medical Center",
    "Harborview Specialty Group",
    "Piedmont Neurosurgical Associates",
    "Great Lakes Children's Hospital",
    "Frontier Trauma Center",
    "Riverside Brain and Spine",
    "South Bay Medical School",
]

FIRST_NAMES = [
    "Avery", "Jordan", "Taylor", "Morgan", "Riley", "Casey", "Drew", "Quinn",
    "Reese", "Alex", "Sam", "Jamie", "Cameron", "Rowan", "Maya", "Nina",
    "Priya", "Elena", "Marcus", "Owen", "Leah", "Noah", "Iris", "Theo",
]
LAST_NAMES = [
    "Patel", "Chen", "Rivera", "Johnson", "Okafor", "Kim", "Santos", "Nguyen",
    "Williams", "Shah", "Garcia", "Miller", "Haddad", "Singh", "Brown",
    "Thomas", "Lopez", "Kapoor", "Wilson", "Ahmed", "Lee", "Roberts",
]

PRACTICE_SETTINGS = ["Academic", "Hybrid academic-community", "Community", "Children's hospital", "Private practice"]

TAGS_BY_SUBSPECIALTY = {
    "Cerebrovascular": ["aneurysm", "AVM", "endovascular", "bypass", "ischemic stroke", "vascular malformation"],
    "Neuro-oncology": ["glioma", "awake mapping", "tumor board", "meningioma", "repeat resection", "language mapping"],
    "Spine": ["deformity", "minimally invasive spine", "revision surgery", "spondylolisthesis", "navigation"],
    "Pediatric": ["hydrocephalus", "craniosynostosis", "pediatric tumor", "chiari", "epilepsy surgery"],
    "Functional": ["DBS", "epilepsy", "movement disorders", "neuromodulation", "pain"],
    "Trauma": ["TBI", "decompressive craniectomy", "ICU", "spine trauma", "triage"],
    "Peripheral nerve": ["nerve repair", "brachial plexus", "entrapment", "nerve transfer", "pain"],
    "Skull base": ["endoscopic skull base", "meningioma", "acoustic neuroma", "pituitary", "cranial nerves"],
}

MEMBER_COUNTS = {
    "Cerebrovascular": 38,
    "Neuro-oncology": 36,
    "Spine": 44,
    "Pediatric": 28,
    "Functional": 26,
    "Trauma": 30,
    "Peripheral nerve": 22,
    "Skull base": 26,
}

ACTIVITY_PROFILES = {
    "Cerebrovascular": (0.58, 0.42, 8.7),
    "Neuro-oncology": (0.53, 0.39, 8.4),
    "Spine": (0.30, 0.20, 6.3),
    "Pediatric": (0.34, 0.25, 6.8),
    "Functional": (0.28, 0.23, 6.5),
    "Trauma": (0.25, 0.18, 5.9),
    "Peripheral nerve": (0.22, 0.14, 5.4),
    "Skull base": (0.33, 0.24, 6.7),
}


def _name(rng: random.Random, index: int) -> str:
    return f"Dr. {rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)} {index}"


def _tag_string(tags: list[str]) -> str:
    return "; ".join(tags)


def generate_members(seed: int = SEED) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    index = 1
    for subspecialty in SUBSPECIALTIES:
        repeat_prob, contributor_prob, mean_interest = ACTIVITY_PROFILES[subspecialty]
        tags = TAGS_BY_SUBSPECIALTY[subspecialty]
        for _ in range(MEMBER_COUNTS[subspecialty]):
            repeated = rng.random() < repeat_prob
            active_weeks = rng.choice([2, 3, 4]) if repeated else rng.choice([0, 1])
            contributed = rng.random() < contributor_prob
            contributions = rng.randint(1, 5) if contributed else 0
            last_active = TODAY - timedelta(days=rng.randint(0, 27 if active_weeks else 74))
            selected_tags = rng.sample(tags, k=min(3, len(tags)))
            rows.append(
                {
                    "physician_id": f"PHY-{index:04d}",
                    "name": _name(rng, index),
                    "institution": rng.choice(INSTITUTIONS),
                    "subspecialty": subspecialty,
                    "practice_setting": rng.choice(PRACTICE_SETTINGS),
                    "join_date": TODAY - timedelta(days=rng.randint(28, 63)),
                    "last_active_date": last_active,
                    "active_weeks_last_4": active_weeks,
                    "rounds_opened_last_4": rng.randint(active_weeks, max(active_weeks + 1, 6)),
                    "contributions_last_4": contributions,
                    "shares_last_4": rng.randint(0, 3 if contributed else 1),
                    "follows_last_4": rng.randint(0, 6),
                    "referral_source": rng.choice(["Founding invite", "Peer nomination", "Conference list", "Institution champion"]),
                    "expertise_tags": _tag_string(selected_tags),
                    "survey_interest_score": max(1, min(10, round(rng.gauss(mean_interest, 1.1)))),
                    "willing_to_advise": rng.random() < (0.34 if contributed else 0.12),
                    "willing_to_nominate_peer": rng.random() < (0.42 if contributed else 0.15),
                }
            )
            index += 1
    return pd.DataFrame(rows)


def generate_prospects(seed: int = SEED + 1) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    prospect_mix = []
    for subspecialty in SUBSPECIALTIES:
        if subspecialty in {"Cerebrovascular", "Neuro-oncology"}:
            count = 10
        elif subspecialty in {"Spine", "Pediatric", "Functional", "Skull base"}:
            count = 7
        else:
            count = 6
        prospect_mix.extend([subspecialty] * count)
    prospect_mix = prospect_mix[:60]
    rng.shuffle(prospect_mix)
    for index, subspecialty in enumerate(prospect_mix, start=1):
        tags = TAGS_BY_SUBSPECIALTY[subspecialty]
        selected_tags = rng.sample(tags, k=min(3, len(tags)))
        setting = rng.choice(PRACTICE_SETTINGS)
        rows.append(
            {
                "prospect_id": f"PRO-{index:04d}",
                "name": _name(rng, 500 + index),
                "institution": rng.choice(INSTITUTIONS + ["Mountain West Neurosurgery", "Atlantic Brain Institute", "Prairie Health"]),
                "subspecialty": subspecialty,
                "practice_setting": setting,
                "expertise_tags": _tag_string(selected_tags),
                "possible_peer_connection": rng.choice(["", "Current contributor nomination", "Same institution as member", "Shared fellowship network"]),
                "institution_already_represented": rng.random() < 0.55,
                "short_bio": f"Synthetic {setting.lower()} neurosurgeon focused on {', '.join(selected_tags[:2])}.",
            }
        )
    return pd.DataFrame(rows)


def generate_historical_rounds() -> pd.DataFrame:
    rows = [
        ("RND-001", "Incidental aneurysm: treat or monitor?", "Cerebrovascular", "Aneurysm management", "Focused gray-zone decision", 0.68, 0.31, 18, 9, 22, 0.27, 5),
        ("RND-002", "AVM staged treatment debate", "Cerebrovascular", "Treatment sequencing", "Case comparison", 0.61, 0.24, 11, 6, 16, 0.19, 3),
        ("RND-003", "Monthly cerebrovascular research roundup", "Cerebrovascular", "Literature update", "Broad research roundup", 0.37, 0.08, 3, 1, 18, 0.04, 0),
        ("RND-004", "Awake mapping threshold discussion", "Neuro-oncology", "Awake mapping", "Focused gray-zone decision", 0.65, 0.29, 14, 8, 20, 0.24, 4),
        ("RND-005", "Recurrent glioma repeat resection", "Neuro-oncology", "Recurrent glioma", "Case comparison", 0.58, 0.22, 9, 5, 15, 0.17, 2),
        ("RND-006", "Neuro-oncology trial digest", "Neuro-oncology", "Research digest", "Broad research roundup", 0.41, 0.09, 2, 1, 12, 0.08, 0),
        ("RND-007", "Revision spine decision triggers", "Spine", "Revision surgery", "Decision framework discussion", 0.50, 0.16, 6, 4, 12, 0.10, 1),
        ("RND-008", "Pediatric hydrocephalus case selection", "Pediatric", "Hydrocephalus", "Focused gray-zone decision", 0.54, 0.19, 7, 4, 10, 0.16, 2),
        ("RND-009", "DBS programming practice variation", "Functional", "Neuromodulation", "Panel prompt", 0.47, 0.15, 5, 2, 9, 0.11, 1),
        ("RND-010", "Trauma triage weekend scenario", "Trauma", "TBI triage", "Case comparison", 0.43, 0.12, 4, 3, 11, 0.09, 1),
        ("RND-011", "Peripheral nerve literature scan", "Peripheral nerve", "Research digest", "Broad research roundup", 0.31, 0.05, 1, 0, 8, 0.00, 0),
        ("RND-012", "Skull base combined approach planning", "Skull base", "Combined approach", "Focused gray-zone decision", 0.52, 0.18, 6, 4, 13, 0.15, 2),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "round_id", "round_title", "subspecialty", "clinical_decision_theme", "round_format",
            "open_rate", "contribution_rate", "shares", "reactivated_users", "external_invites_sent",
            "external_invite_conversion", "four_week_retained_invited_users",
        ],
    ).assign(launch_date=lambda df: [TODAY - timedelta(days=7 * (len(df) - i)) for i in range(len(df))])


def generate_survey_responses(seed: int = SEED + 2) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    index = 1
    for subspecialty in SUBSPECIALTIES:
        count = 8 if subspecialty in {"Cerebrovascular", "Neuro-oncology"} else 4
        tags = TAGS_BY_SUBSPECIALTY[subspecialty]
        for _ in range(count):
            interest_base = 9 if subspecialty in {"Cerebrovascular", "Neuro-oncology"} else rng.choice([5, 6, 7, 8])
            engagement = rng.choice(["Active", "Lapsed"])
            rows.append(
                {
                    "respondent_id": f"SRV-{index:04d}",
                    "subspecialty": subspecialty,
                    "engagement_status": engagement,
                    "desired_discussion_topics": _tag_string(rng.sample(tags, k=2)),
                    "preferred_format": rng.choice(["Focused gray-zone decision", "Case comparison", "Panel prompt"]),
                    "reason_for_returning": "Specific unresolved decision with peers" if engagement == "Active" else "A narrowly relevant Round with known contributors",
                    "reason_for_lapsing": "" if engagement == "Active" else rng.choice(["Too broad", "Not enough subspecialty depth", "Missed weekly habit"]),
                    "interest_in_gray_zone_discussions": max(1, min(10, interest_base + rng.choice([-1, 0, 0, 1]))),
                    "willingness_to_contribute": rng.choice([6, 7, 8, 9]) if interest_base >= 8 else rng.choice([3, 4, 5, 6]),
                    "willingness_to_join_live_event": rng.choice([4, 5, 6, 7, 8]),
                }
            )
            index += 1
    return pd.DataFrame(rows)


def generate_all(data_dir: Path = DATA_DIR) -> dict[str, pd.DataFrame]:
    data_dir.mkdir(parents=True, exist_ok=True)
    datasets = {
        "members": generate_members(),
        "prospects": generate_prospects(),
        "historical_rounds": generate_historical_rounds(),
        "survey_responses": generate_survey_responses(),
    }
    for name, df in datasets.items():
        df.to_csv(data_dir / f"{name}.csv", index=False)
    return datasets


if __name__ == "__main__":
    generate_all()
    print(f"Generated deterministic synthetic data in {DATA_DIR}")
