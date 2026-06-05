# GrowthLoop for Clinician Communities

GrowthLoop is a transparent growth-operations copilot for clinician communities. It helps teams prioritize community segments, test focused discussion formats, curate relevant participants, track durable outcomes, and scale only the loops that work.

**Independent portfolio project. Synthetic data only. Not affiliated with any healthcare company. No clinical decision support.**

## Overview

GrowthLoop demonstrates an illustrative growth challenge for a synthetic neurosurgery community: how to identify where recurring member value is strongest, run focused community Rounds, invite relevant participants, and decide whether each loop should scale, iterate, or stop.

The prototype is intentionally deterministic and auditable. It uses synthetic member, prospect, survey, and historical experiment data so the workflow can be inspected without private data or external services.

## Why This Project Exists

Clinician-community growth should be measured through both direct acquisition and durable engagement. A format that creates new registrations but does not retain participants is not the same as a loop that continues producing useful peer discussion.

GrowthLoop separates:

- direct registrations;
- four-week retained additions;
- reactivation and engagement quality signals;
- discussion-density guardrails.

All assumptions are visible and editable where appropriate.

## Workflow

1. **Prioritize Subspecialties**: Rank synthetic community segments using repeat activity, active contributor count, and survey demand.
2. **Plan Next Round**: Select a candidate community Round and review a qualitative experiment-fit rubric.
3. **Build Target Audience**: Curate anchor contributors, lapsed members, and external prospects using auditable weighted scoring.
4. **Track Experiments**: Review synthetic historical outcomes and transparent Scale / Iterate / Stop decisions.
5. **Simulate Quarterly Growth**: Estimate direct registrations, durable retained additions, and scenario sensitivity for one validated loop.

Core operating loop:

```text
Prioritize recurring value -> test focused community Rounds -> curate relevant participants -> track durable outcomes -> scale only validated loops
```

## Design Principles

- **Auditable assumptions**: Rubrics, formulas, weights, and model notes are visible.
- **Human review**: Outreach drafts are deterministic templates or optional AI-assisted drafts for review, never automatic sends.
- **AI as an optional accelerator**: Live AI can refine copy locally when explicitly enabled, but it does not select physicians, score candidates, or make decisions.
- **No clinical decision support**: The app supports growth operations only.
- **Synthetic data only**: Names, institutions, surveys, and experiment results are illustrative.

## Public Demo Mode

Public demo mode is safe by default.

When `PUBLIC_DEMO_MODE=true` or the variable is missing:

- deterministic templates remain available;
- all five tabs remain interactive;
- editable scoring assumptions and simulator controls still work;
- live AI refinement controls are hidden;
- no OpenAI client is created;
- no API call can occur.

For local experimentation only, optional live AI copy refinement can be enabled by setting `PUBLIC_DEMO_MODE=false` and providing `OPENAI_API_KEY` through local environment variables. Live mode still requires explicit button clicks and human review.

## Local Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_generation
pytest
streamlit run app.py
```

If the CSV files in `data/` are missing, the app regenerates them deterministically.

## Deployment

Suggested Streamlit Community Cloud settings:

- Repository: `growthloop-clinician-communities`
- Branch: `main`
- Entrypoint: `app.py`
- Optional secret:

```toml
PUBLIC_DEMO_MODE = "true"
```

Do not add API keys to the public deployment unless you intentionally want to configure private local behavior elsewhere.

## Tech Stack

- Python
- Streamlit
- pandas
- Plotly
- pytest
- Optional OpenAI API integration for local, explicit-click copy refinement

## Screenshots

Placeholder paths for future public screenshots:

- `docs/screenshots/prioritize-subspecialties.png`
- `docs/screenshots/build-target-audience.png`
- `docs/screenshots/simulate-quarterly-growth.png`

Screenshots are not included unless intentionally added to this sanitized repository.

## Disclaimer

Independent portfolio project. Synthetic data only. Not affiliated with any healthcare company. No clinical decision support.
