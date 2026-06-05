from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.ai_helpers import (
    LIVE_MODE,
    PUBLIC_DEMO_NOTE,
    TEMPLATE_MODE,
    get_connection_status,
    load_ai_config,
    refine_external_prospect,
    refine_outreach_draft,
    refinement_cache_key,
)
from src.audience_builder import build_audience, display_name, format_tags, parse_tags
from src.audience_builder import DEFAULT_AUDIENCE_WEIGHTS, SCORING_RULES, valid_weights
from src.data_generation import DATA_DIR, generate_all
from src.growth_simulator import (
    CURRENT_COMMUNITY_SIZE,
    ROUND_FORMATS,
    baseline_slider_defaults,
    discussion_density_label,
    historical_format_baseline,
    project_growth,
    scenario_projection,
    weekly_registration_equivalent,
)
from src.outreach import generate_outreach_draft
from src.round_planning import DEFAULT_ROUND_TITLE, SUBSPECIALTIES, classify_experiment_fit, get_round_ideas, round_fit_rubric
from src.scoring import add_experiment_decisions, calculate_subspecialty_priority


PUBLIC_DISCLAIMER = (
    "Independent portfolio project. Synthetic data only. Not affiliated with any healthcare company. "
    "No clinical decision support."
)


st.set_page_config(page_title="GrowthLoop for Clinician Communities", page_icon="G", layout="wide")


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
          --gl-bg: #fbf7f1;
          --gl-navy: #10243f;
          --gl-teal: #2b7a78;
          --gl-blush: #d99a8f;
          --gl-line: #e8ded3;
        }
        .stApp { background: var(--gl-bg); color: #1d2733; }
        h1, h2, h3 { color: var(--gl-navy); font-family: Georgia, 'Times New Roman', serif; letter-spacing: 0; }
        p, li, div, span { font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
        .banner {
          background: #fffaf4;
          border: 1px solid var(--gl-line);
          border-left: 5px solid var(--gl-teal);
          padding: 0.8rem 1rem;
          border-radius: 8px;
          color: var(--gl-navy);
          margin-bottom: 1rem;
        }
        .metric-card {
          background: white;
          border: 1px solid var(--gl-line);
          border-radius: 8px;
          padding: 1rem;
          min-height: 105px;
        }
        .soft-card {
          background: white;
          border: 1px solid var(--gl-line);
          border-radius: 8px;
          padding: 1rem;
          margin: 0.4rem 0 0.8rem 0;
        }
        .note {
          color: #5f6670;
          font-size: 0.92rem;
        }
        .badge {
          display: inline-block;
          background: #eef5f2;
          border: 1px solid #d7e7e2;
          color: #244d4a;
          border-radius: 999px;
          padding: 0.16rem 0.48rem;
          margin: 0.1rem 0.25rem 0.35rem 0;
          font-size: 0.82rem;
        }
        .decision-scale {
          background: #e6f3ef;
          color: #1f625f;
          border-left: 4px solid #2b7a78;
        }
        .decision-iterate {
          background: #f5f1eb;
          color: #4f5661;
          border-left: 4px solid #9b9b91;
        }
        .decision-stop {
          background: #fbefed;
          color: #8c4b43;
          border-left: 4px solid #d99a8f;
        }
        div[data-testid="stMetricValue"] { color: var(--gl-navy); }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    expected = [
        DATA_DIR / "members.csv",
        DATA_DIR / "prospects.csv",
        DATA_DIR / "historical_rounds.csv",
        DATA_DIR / "survey_responses.csv",
    ]
    if not all(path.exists() for path in expected):
        generate_all(DATA_DIR)
    members = pd.read_csv(DATA_DIR / "members.csv")
    prospects = pd.read_csv(DATA_DIR / "prospects.csv").fillna("")
    rounds = pd.read_csv(DATA_DIR / "historical_rounds.csv")
    surveys = pd.read_csv(DATA_DIR / "survey_responses.csv")
    return members, prospects, rounds, surveys


def pct(value: float) -> str:
    return f"{value:.0%}"


def fit_label(idea: dict) -> str:
    return idea.get("relative_fit_label", "Medium fit")


def badge(text: str) -> str:
    return f'<span class="badge">{text}</span>'


def human_tags(tags: str, limit: int = 2) -> list[str]:
    return [format_tags([tag]) for tag in sorted(parse_tags(tags))[:limit]]


def days_since(value: str) -> int:
    return int((pd.Timestamp("2026-05-31") - pd.to_datetime(value)).days)


def round_id(round_idea: dict) -> str:
    return round_idea.get("round_id") or round_idea.get("short_label") or round_idea["round_title"]


def physician_id(row: pd.Series) -> str:
    return str(row.get("prospect_id") or row.get("physician_id") or display_name(row["name"]))


def ensure_ai_state() -> None:
    st.session_state.setdefault("ai_refinements", {})
    st.session_state.setdefault("ai_unavailable", False)
    st.session_state.setdefault("ai_connected", False)
    st.session_state.setdefault("sim_invite_conversion_pct", 20)
    st.session_state.setdefault("sim_retention_pct", 40)
    st.session_state.setdefault("audience_weights", {k: v.copy() for k, v in DEFAULT_AUDIENCE_WEIGHTS.items()})
    st.session_state.setdefault("audience_weight_editors", {k: v.copy() for k, v in DEFAULT_AUDIENCE_WEIGHTS.items()})
    st.session_state.setdefault("audience_weight_reset_nonce", {k: 0 for k in DEFAULT_AUDIENCE_WEIGHTS})


def score_value(row: pd.Series) -> float:
    return float(row.get("recommendation_score", 0))


def breakdown_lines(row: pd.Series) -> str:
    lines = []
    for item in row.get("score_breakdown", []):
        lines.append(
            f"{item['factor']}: {item['component_score']:.1f} x {item['weight']:.0f}% = {item['points']:.1f} pts"
        )
    return "\n".join(lines)


def audit_summary(row: pd.Series, audience_type: str) -> str:
    name = display_name(row["name"])
    expertise = row.get("topic_overlap_labels", "related expertise")
    if audience_type == "anchor":
        return (
            f"{name} is a useful anchor candidate because the selected Round overlaps with {expertise} "
            f"and this physician has recent activity plus prior meaningful contributions."
        )
    if audience_type == "lapsed":
        return (
            f"{name} may be worth reactivating because the selected Round overlaps with prior interests "
            "and creates a relevant reason to return."
        )
    signals = row.get("signals", {}) if isinstance(row.get("signals", {}), dict) else {}
    peer = " Possible peer signal is retained as an internal operational note." if signals.get("possible_peer_connection") else ""
    return (
        f"{name} may broaden the discussion through {expertise} and a {str(row.get('practice_setting', '')).lower()} perspective."
        f"{peer}"
    )


def render_score_audit(row: pd.Series, audience_type: str, score_label: str) -> None:
    title = {
        "anchor": "Why this contributor?",
        "lapsed": "Why reactivate this member?",
        "external": "Why this physician?",
    }[audience_type]
    with st.expander(title):
        st.write(audit_summary(row, audience_type))
        lines = breakdown_lines(row)
        if lines:
            st.text(lines)
        st.write(f"**{score_label}: {score_value(row):.1f} / 100**")
        if audience_type == "external":
            signals = row.get("signals", {}) if isinstance(row.get("signals", {}), dict) else {}
            peer = signals.get("possible_peer_connection")
            if peer:
                st.caption(f"Internal peer signal: {peer}")


def format_weight_formula(score_label: str, weights: dict[str, int | float], aliases: dict[str, str] | None = None) -> str:
    aliases = aliases or {}
    parts = [f"{float(weight):.0f}% {aliases.get(name, name).lower()}" for name, weight in weights.items()]
    return f"{score_label} = " + " + ".join(parts)


def render_weight_tab(segment: str, score_label: str, aliases: dict[str, str]) -> None:
    applied_weights = st.session_state["audience_weights"][segment]
    formula = format_weight_formula(score_label, applied_weights, aliases)
    st.markdown(f"**Applied formula**  \n{formula}")
    st.caption("Rules used: " + " ".join(SCORING_RULES[segment]))
    editor = st.session_state["audience_weight_editors"].setdefault(
        segment,
        st.session_state["audience_weights"][segment].copy(),
    )
    nonce = st.session_state["audience_weight_reset_nonce"].setdefault(segment, 0)
    for factor in DEFAULT_AUDIENCE_WEIGHTS[segment]:
        widget_key = f"weight_{segment}_{factor}_{nonce}"
        editor[factor] = int(st.number_input(
            factor,
            min_value=0,
            max_value=100,
            value=int(editor.get(factor, DEFAULT_AUDIENCE_WEIGHTS[segment][factor])),
            step=5,
            key=widget_key,
        ))
    total = sum(editor.values())
    st.caption(f"Current edited total: {total}%")
    apply_col, reset_col = st.columns(2)
    if apply_col.button("Apply weights", key=f"apply_weights_{segment}"):
        if valid_weights(editor):
            st.session_state["audience_weights"][segment] = editor.copy()
            st.success(f"{score_label} weights applied.")
            st.rerun()
        else:
            st.warning("Weights must sum to 100%. Previous valid weights remain applied.")
    if reset_col.button("Reset default weights", key=f"reset_weights_{segment}"):
        st.session_state["audience_weights"][segment] = DEFAULT_AUDIENCE_WEIGHTS[segment].copy()
        st.session_state["audience_weight_editors"][segment] = DEFAULT_AUDIENCE_WEIGHTS[segment].copy()
        st.session_state["audience_weight_reset_nonce"][segment] = nonce + 1
        st.rerun()


def render_scoring_assumptions() -> None:
    with st.expander("Scoring assumptions · illustrative and editable", expanded=False):
        st.caption(
            "Scores are transparent weighted sums of bounded 0-100 components. Rankings recalculate after Apply weights."
        )
        t1, t2, t3 = st.tabs(["Anchor contributors", "Lapsed members", "External prospects"])
        with t1:
            render_weight_tab(
                "anchor",
                "Round fit",
                {
                    "Topic expertise overlap": "expertise overlap",
                    "Recent activity": "recent activity",
                    "Prior meaningful contributions": "prior contributions",
                    "Adds a useful perspective or practice setting": "perspective diversity",
                },
            )
        with t2:
            render_weight_tab(
                "lapsed",
                "Reactivation fit",
                {
                    "Topic expertise overlap": "expertise overlap",
                    "Prior engagement with relevant discussions": "prior relevant engagement",
                    "Recency of lapse": "lapse recency",
                    "Survey interest": "survey interest",
                },
            )
        with t3:
            render_weight_tab(
                "external",
                "Invitation fit",
                {
                    "Topic expertise overlap": "expertise overlap",
                    "Subspecialty match": "subspecialty match",
                    "Adds a missing practice-setting perspective": "missing-perspective signal",
                    "Institution diversity": "institution diversity",
                    "Possible peer connection": "possible peer connection",
                },
            )


def ai_status_text(mode: str, config) -> str:
    return get_connection_status(
        mode,
        unavailable=st.session_state.get("ai_unavailable", False),
        connected=st.session_state.get("ai_connected", False),
        config=config,
    )


def render_status(placeholder, mode: str, config) -> None:
    status = ai_status_text(mode, config)
    if status == "Live AI unavailable: using templates":
        placeholder.warning(status)
    elif status == "Live AI connected":
        placeholder.success(status)
    else:
        placeholder.info(status)


def ai_context(row: pd.Series, round_idea: dict, audience_type: str, deterministic_draft: str) -> dict:
    signals = row.get("signals", {}) if isinstance(row.get("signals", {}), dict) else {}
    return {
        "selected_round_id": round_id(round_idea),
        "selected_round_question": round_idea["round_title"],
        "selected_subspecialty": round_idea.get("subspecialty", row.get("subspecialty", "")),
        "audience_type": audience_type,
        "physician_display_name": display_name(row["name"]),
        "institution": row.get("institution", ""),
        "practice_setting": row.get("practice_setting", ""),
        "relevant_expertise_signals": row.get("topic_overlap_labels", ""),
        "missing_perspective_signal": "May add a missing perspective" if signals.get("missing_perspective") else "",
        "peer_connection_signal": signals.get("possible_peer_connection", ""),
        "deterministic_explanation": row.get("why_this_physician", ""),
        "deterministic_outreach_draft": deterministic_draft,
    }


def outreach_ai_context(row: pd.Series, round_idea: dict, audience_type: str, deterministic_draft: str) -> dict:
    context = ai_context(row, round_idea, audience_type, deterministic_draft)
    context.pop("peer_connection_signal", None)
    if audience_type == "external":
        context.pop("deterministic_explanation", None)
    return context


def handle_ai_result(result, key: str, status_placeholder, mode: str, config) -> None:
    if result.ok:
        st.session_state["ai_refinements"][key] = result
        st.session_state["ai_connected"] = True
        st.session_state["ai_unavailable"] = False
    else:
        st.session_state["ai_unavailable"] = True
        st.session_state["ai_connected"] = False
        st.warning(result.warning or "Live AI is unavailable right now, so the deterministic template is shown.")
    render_status(status_placeholder, mode, config)


def person_signals(row: pd.Series, audience_type: str) -> list[str]:
    topic_labels = str(row.get("topic_overlap_labels", "Related neurosurgery expertise"))
    first_topic = topic_labels.split(";")[0].strip()
    tags = human_tags(row.get("expertise_tags", ""))
    expertise = f"{first_topic} expertise" if first_topic != "Related neurosurgery expertise" else (
        f"{tags[0]} expertise" if tags else "Relevant expertise"
    )
    if audience_type == "anchor":
        return [
            f"Active in {int(row['active_weeks_last_4'])} of last 4 weeks",
            f"{int(row['contributions_last_4'])} prior contributions",
            expertise,
        ]
    if audience_type == "lapsed":
        return [
            f"Last active {days_since(row['last_active_date'])} days ago",
            "Opened prior Round" if int(row["rounds_opened_last_4"]) else "High survey interest",
            expertise,
        ]
    signals = row.get("signals", {})
    external = []
    if signals.get("subspecialty_match"):
        external.append("Subspecialty match")
    if signals.get("practice_setting_diversity"):
        external.append(f"Adds {row['practice_setting'].lower()} perspective")
    if signals.get("possible_peer_connection"):
        external.append("Possible peer connection")
    if len(external) < 3 and signals.get("institution_diversity"):
        external.append("Adds institution diversity")
    return external[:3] or ["Relevant expertise"]


def visible_people(df: pd.DataFrame, default_count: int, label: str) -> pd.DataFrame:
    if len(df) <= default_count:
        return df
    show_more = st.checkbox(f"Show more {label}", value=False)
    return df if show_more else df.head(default_count)


def display_people(
    df: pd.DataFrame,
    audience_type: str,
    round_idea: dict,
    score_label: str,
    default_count: int,
    show_more_label: str,
    mode: str,
    config,
    status_placeholder,
    show_why: bool = False,
) -> None:
    if df.empty:
        st.info("No matching synthetic physicians found for this section.")
        return
    visible = visible_people(df, default_count, show_more_label)
    for _, row in visible.iterrows():
        with st.container(border=True):
            cols = st.columns([2.1, 1.5, 1.5, 1.2])
            cols[0].markdown(f"**{display_name(row['name'])}**  \n{row['institution']}")
            cols[1].markdown(f"**{row['subspecialty']}**  \n{row['practice_setting']}")
            cols[2].markdown(f"**Relevant expertise**  \n{row.get('topic_overlap_labels', format_tags(row['expertise_tags']))}")
            cols[3].metric(score_label, f"{score_value(row):.0f}")
            st.markdown(" ".join(badge(signal) for signal in person_signals(row, audience_type)), unsafe_allow_html=True)
            st.caption(row["recommended_action"])
            deterministic_draft = generate_outreach_draft(row.to_dict(), round_idea, audience_type)
            cache_key = refinement_cache_key(round_id(round_idea), physician_id(row), audience_type)
            render_score_audit(row, audience_type, score_label)
            if show_why:
                cached = st.session_state["ai_refinements"].get(cache_key)
                if cached and cached.why_recommendation:
                    with st.expander("AI-assisted operational summary"):
                        st.markdown("**Review before use.**")
                        st.markdown(cached.why_recommendation)
            with st.expander("Outreach draft"):
                st.text(deterministic_draft)
                cached = st.session_state["ai_refinements"].get(cache_key)
                if cached and cached.outreach_draft:
                    label = (
                        "AI-assisted draft only. Human review required before sending."
                        if audience_type == "external"
                        else "AI-assisted draft only. Human review required before sending."
                    )
                    st.markdown(f"**{label}**")
                    st.text(cached.outreach_draft)
                if audience_type in {"anchor", "lapsed"}:
                    if not config.public_demo_mode and st.button("Refine draft with AI", key=f"refine_{cache_key}"):
                        if mode != LIVE_MODE:
                            st.warning("Switch to Live AI-assisted drafting mode to refine this draft.")
                        elif cache_key not in st.session_state["ai_refinements"]:
                            result = refine_outreach_draft(
                                outreach_ai_context(row, round_idea, audience_type, deterministic_draft),
                                config=config,
                            )
                            handle_ai_result(result, cache_key, status_placeholder, mode, config)
                            if result.ok:
                                st.rerun()
                if audience_type == "external":
                    generate_label = (
                        "Regenerate AI-assisted refinement"
                        if cached
                        else "Generate AI-assisted refinement"
                    )
                    if not config.public_demo_mode and st.button(generate_label, key=f"generate_{cache_key}"):
                        if mode != LIVE_MODE:
                            st.warning("Switch to Live AI-assisted drafting mode to generate a refinement.")
                        else:
                            result = refine_external_prospect(
                                ai_context(row, round_idea, audience_type, deterministic_draft),
                                config=config,
                            )
                            handle_ai_result(result, cache_key, status_placeholder, mode, config)
                            if result.ok:
                                st.rerun()
                if cached and st.button("Clear AI-assisted refinement", key=f"clear_{cache_key}"):
                    st.session_state["ai_refinements"].pop(cache_key, None)
                    st.rerun()


def main() -> None:
    ensure_ai_state()
    apply_styles()
    members, prospects, historical_rounds, surveys = load_data()
    priorities = calculate_subspecialty_priority(members, surveys)
    historical_with_decisions = add_experiment_decisions(historical_rounds)
    ai_config = load_ai_config()

    st.title("GrowthLoop for Clinician Communities")
    st.caption("A transparent growth-operations copilot for clinician communities.")
    st.markdown(f'<div class="banner">{PUBLIC_DISCLAIMER}</div>', unsafe_allow_html=True)
    status_placeholder = st.empty()
    if ai_config.public_demo_mode:
        mode = TEMPLATE_MODE
        status_placeholder.info(PUBLIC_DEMO_NOTE)
    else:
        mode = st.radio(
            "Drafting mode",
            [TEMPLATE_MODE, LIVE_MODE],
            index=0,
            horizontal=True,
            key="drafting_mode",
        )
        render_status(status_placeholder, mode, ai_config)
        st.caption("Live AI is an optional copy-refinement layer. It runs only after an explicit refinement button click.")

    with st.sidebar:
        st.header("GrowthLoop")
        st.caption("Template mode remains fully usable without an API key or external API call.")

        st.header("Workflow")
        st.markdown(
            "1. Prioritize subspecialty\n"
            "2. Select Round experiment\n"
            "3. Build target audience\n"
            "4. Draft targeted outreach\n"
            "5. Launch and measure\n"
            "6. Scale, iterate, or stop"
        )

    top_two = priorities.head(2)["subspecialty"].tolist()
    default_subspecialty = "Cerebrovascular" if "Cerebrovascular" in top_two else top_two[0]

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Prioritize Subspecialties",
            "Plan Next Round",
            "Build Target Audience",
            "Track Experiments",
            "Simulate Quarterly Growth",
        ]
    )

    with tab1:
        st.subheader("Prioritize the first 1-2 neurosurgery subspecialties")
        c1, c2, c3 = st.columns(3)
        c1.metric("Current members", len(members))
        c2.metric("Current weekly active usage", "~20%", "launch was ~80%")
        c3.metric("Target weekly active usage", "50%+")
        st.caption(
            "Current weekly active usage refers to activity in the current week. "
            "Repeat activity means active in at least 2 of the last 4 weeks."
        )

        display = priorities.copy()
        display["Repeat activity"] = display["repeat_weekly_activity"].map(pct)
        display["Contributor rate"] = display["active_contributor_rate"].map(pct)
        display["Survey demand"] = display["survey_demand"].map(pct)
        display["Relative priority index"] = display["priority_score"].round(0).astype(int)
        display = display.rename(
            columns={
                "subspecialty": "Subspecialty",
                "total_members": "Members",
                "active_contributors": "Active contributors",
                "survey_responses": "Survey responses",
            }
        )
        st.dataframe(
            display[
                [
                    "Subspecialty",
                    "Members",
                    "Repeat activity",
                    "Active contributors",
                    "Contributor rate",
                    "Survey responses",
                    "Survey demand",
                    "Relative priority index",
                ]
            ],
            hide_index=True,
            width="stretch",
        )

        chart_data = priorities.sort_values("priority_score")
        colors = [
            "#2b7a78" if value in {"Neuro-oncology", "Cerebrovascular"} else "#c9c2b8"
            for value in chart_data["subspecialty"]
        ]
        fig = go.Figure(
            go.Bar(
                x=chart_data["priority_score"].round(0),
                y=chart_data["subspecialty"],
                orientation="h",
                marker_color=colors,
                text=chart_data["priority_score"].round(0).astype(int),
                textposition="outside",
                hovertemplate="%{y}<br>Relative priority index: %{x}<extra></extra>",
            )
        )
        fig.update_layout(
            title="Initial subspecialty priorities",
            height=300,
            margin=dict(l=8, r=24, t=48, b=8),
            xaxis_title="Relative priority index",
            yaxis_title="",
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        fig.update_xaxes(showgrid=False, zeroline=False)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig)

        st.markdown(
            f"""
            <div class="soft-card">
            <b>Recommendation:</b> Prioritize <b>Neuro-oncology</b> and <b>Cerebrovascular</b> first.<br>
            They combine the strongest repeat activity, contributor base, and survey demand.
            <br><br><span class="note">Relative priority index = 40% repeat activity + 35% active contributor count + 25% survey demand.</span>
            <br><span class="note">Survey demand is directional and based on illustrative synthetic responses.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with tab2:
        st.subheader("Plan the next community Round experiment")
        st.info("Illustrative AI-assisted suggestions for growth planning. Physician review required before launch.")
        selected_subspecialty = st.selectbox(
            "Subspecialty",
            SUBSPECIALTIES,
            index=SUBSPECIALTIES.index(default_subspecialty),
        )
        ideas = get_round_ideas(selected_subspecialty)
        labels = [idea.get("short_label", idea["round_title"]) for idea in ideas]
        default_index = next((i for i, idea in enumerate(ideas) if idea["round_title"] == DEFAULT_ROUND_TITLE), 0)
        st.caption(
            "Candidate themes are synthesized from member surveys, engagement patterns, and physician-advisor input, "
            "then reviewed by the growth team before launch."
        )
        selected_label = st.radio("Select a Round experiment", labels, index=default_index)
        selected_round = dict(ideas[labels.index(selected_label)], subspecialty=selected_subspecialty)

        st.markdown(
            f"""
            <div class="soft-card">
            <b>Why test this now?</b><br>
            {selected_subspecialty} ranks among the top initial priorities, with strong repeat activity,
            a meaningful active contributor base, and high survey demand for recurring gray-zone discussions.
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            st.markdown(f"### {selected_round['round_title']}")
            cols = st.columns([1.2, 1.2, 1])
            cols[0].write(f"**Theme:** {selected_round['clinical_decision_theme']}")
            cols[1].write(f"**Format:** {selected_round['round_format']}")
            rubric = round_fit_rubric(selected_round)
            cols[2].metric("Experiment fit", classify_experiment_fit(rubric))
            st.write(selected_round["rationale"])
            st.write(
                f"**Potentially relevant current contributors:** "
                f"{int(selected_round.get('relevant_contributors', 0))}"
            )
            st.markdown(f"**Experiment hypothesis:** {selected_round['hypothesis']}")
            st.caption(
                "Fit is a directional operational signal based on member interest, recurring relevance, "
                "contributor availability, and variation across institutions or practice settings. "
                "It is not a clinical judgment."
            )
            rubric_df = pd.DataFrame(
                [{"Rubric factor": factor, "Signal": value} for factor, value in rubric.items()]
            )
            st.dataframe(rubric_df, hide_index=True, width="stretch")
            with st.expander("How experiment fit is assessed"):
                st.markdown(
                    """
                    **High fit:** strong signals across most rubric dimensions and no critical contributor-availability gap.

                    **Medium fit:** promising signals, but at least one execution gap needs validation.

                    **Low fit:** insufficient evidence of recurring value or insufficient relevant contributors.

                    Physician review required before launch.
                    """
                )

        st.session_state["selected_subspecialty"] = selected_subspecialty
        st.session_state["selected_round"] = selected_round

    with tab3:
        st.subheader("Build the target audience")
        selected_subspecialty = st.session_state.get("selected_subspecialty", default_subspecialty)
        selected_round = st.session_state.get(
            "selected_round",
            dict(get_round_ideas(default_subspecialty)[0], subspecialty=default_subspecialty),
        )
        st.write(f"Selected Round: **{selected_round['round_title']}**")
        audience = build_audience(members, prospects, selected_subspecialty, selected_round, st.session_state["audience_weights"])
        st.markdown(
            """
            <div class="soft-card">
            <b>Audience plan for this experiment</b><br>
            3 anchor contributors | 3 lapsed members for reactivation | 4 external prospects | optional peer nomination
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(
            "Fit scores are relative operational signals for this Round, not evaluations of physician quality or clinical judgment."
        )
        render_scoring_assumptions()

        st.markdown("### A. Anchor contributors")
        display_people(
            audience["anchors"],
            "anchor",
            selected_round,
            "Round fit",
            3,
            "anchor contributors",
            mode,
            ai_config,
            status_placeholder,
        )

        st.markdown("### B. Lapsed members for reactivation")
        display_people(
            audience["lapsed"],
            "lapsed",
            selected_round,
            "Reactivation fit",
            3,
            "reactivation candidates",
            mode,
            ai_config,
            status_placeholder,
        )

        st.markdown("### C. External physician prospects")
        st.caption("Invitation fit is calculated dynamically from the selected Round and current anchor audience.")
        st.markdown(
            """
            <div class="soft-card">
            <b>Current audience gap:</b><br>
            The anchor group is weighted toward academic perspectives. Prioritize 1-2 external physicians from
            community or private-practice settings to broaden the discussion.
            </div>
            """,
            unsafe_allow_html=True,
        )
        display_people(
            audience["external"],
            "external",
            selected_round,
            "Invitation fit",
            4,
            "external prospects",
            mode,
            ai_config,
            status_placeholder,
            show_why=True,
        )

        st.markdown("### D. Optional peer nomination")
        st.caption("Use selectively after a physician agrees to contribute. This is an optional follow-up, not a required referral request.")
        include_nomination = st.checkbox("Include an optional peer-nomination follow-up")
        if include_nomination:
            st.text_area(
                "Optional follow-up draft",
                value=(
                    "Is there one colleague whose perspective would meaningfully strengthen this discussion?\n\n"
                    "If someone comes to mind, feel free to share their name or email. No obligation at all."
                ),
                height=120,
            )
            st.caption("Draft only. Human review required before sending.")

    with tab4:
        st.subheader("Track experiments and decide what to do next")
        d1, d2, d3 = st.columns(3)
        d1.markdown(
            '<div class="soft-card decision-scale"><b>Scale</b><br>Strong contributions plus retained invited users or meaningful reactivation.</div>',
            unsafe_allow_html=True,
        )
        d2.markdown(
            '<div class="soft-card decision-iterate"><b>Iterate</b><br>Some positive signals, but retention or conversion remains weak.</div>',
            unsafe_allow_html=True,
        )
        d3.markdown(
            '<div class="soft-card decision-stop"><b>Stop</b><br>Weak engagement and no evidence of retained growth.</div>',
            unsafe_allow_html=True,
        )
        with st.expander("Illustrative thresholds used in this prototype"):
            st.markdown(
                """
                **Scale** when contribution rate is at least 24%, external invite conversion is at least 18%,
                and either 3+ invited physicians remain active after four weeks or 7+ users are reactivated.

                **Stop** when contribution rate is below 10%, external invite conversion is below 8%,
                no invited physicians remain active after four weeks, and no more than 1 user is reactivated.

                **Iterate** for all other outcomes.

                *These thresholds are illustrative and should be recalibrated using live baseline data.*
                """
            )

        filter_options = ["All subspecialties"] + SUBSPECIALTIES
        selected_filter = st.selectbox("Filter by subspecialty", filter_options)
        filtered_rounds = historical_with_decisions.copy()
        if selected_filter != "All subspecialties":
            filtered_rounds = filtered_rounds[filtered_rounds["subspecialty"] == selected_filter]

        table = filtered_rounds.copy()
        table = table.rename(
            columns={
                "round_title": "Round",
                "subspecialty": "Subspecialty",
                "round_format": "Format",
                "open_rate": "Open rate",
                "contribution_rate": "Contribution rate",
                "reactivated_users": "Reactivated users",
                "external_invite_conversion": "Invite conversion",
                "four_week_retained_invited_users": "4-week retained invitees",
                "decision": "Decision",
            }
        )
        table["Open rate"] = table["Open rate"].map(pct)
        table["Contribution rate"] = table["Contribution rate"].map(pct)
        table["Invite conversion"] = table["Invite conversion"].map(pct)

        def style_decision(value: str) -> str:
            if value == "Scale":
                return "background-color: #e6f3ef; color: #1f625f; font-weight: 700"
            if value == "Stop":
                return "background-color: #fbefed; color: #8c4b43; font-weight: 700"
            return "background-color: #f5f1eb; color: #4f5661; font-weight: 700"

        visible_cols = [
            "Round",
            "Subspecialty",
            "Format",
            "Open rate",
            "Contribution rate",
            "Reactivated users",
            "Invite conversion",
            "4-week retained invitees",
            "Decision",
        ]
        st.dataframe(
            table[visible_cols].style.map(style_decision, subset=["Decision"]),
            hide_index=True,
            width="stretch",
        )

        selected_experiment = st.selectbox(
            "Select a historical experiment",
            filtered_rounds["round_title"].tolist(),
        )
        selected_row = filtered_rounds[filtered_rounds["round_title"] == selected_experiment].iloc[0]
        retained = int(selected_row["four_week_retained_invited_users"])
        invited = int(selected_row["external_invites_sent"])
        retained_yield = retained / invited if invited else 0
        st.markdown(
            f"""
            <div class="soft-card">
            <b>Why this decision?</b><br>
            <b>{selected_row['decision']}:</b> contribution rate was {pct(selected_row['contribution_rate'])},
            invite conversion was {pct(selected_row['external_invite_conversion'])},
            and reactivated users were {int(selected_row['reactivated_users'])}.<br>
            {retained} of {invited} invited physicians remained active after four weeks.
            Retained invite yield: {pct(retained_yield)}.<br>
            <span class="note">{selected_row['decision_explanation']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        by_format = historical_with_decisions.groupby("round_format", as_index=False).agg(
            contribution_rate=("contribution_rate", "mean"),
            retained=("four_week_retained_invited_users", "mean"),
            reactivated_users=("reactivated_users", "mean"),
            experiments=("round_id", "count"),
        )
        format_colors = {
            "Focused gray-zone decision": "#2b7a78",
            "Broad research roundup": "#d99a8f",
        }
        fig = go.Figure(
            go.Bar(
                x=by_format["round_format"],
                y=by_format["contribution_rate"],
                marker_color=[format_colors.get(fmt, "#c9c2b8") for fmt in by_format["round_format"]],
                text=[f"{value:.1f} retained" for value in by_format["retained"]],
                textposition="outside",
                customdata=by_format[["experiments"]],
                hovertemplate="%{x}<br>Avg contribution rate: %{y:.0%}<br>Experiments: %{customdata[0]}<extra></extra>",
            )
        )
        fig.update_yaxes(tickformat=".0%")
        max_rate = float(by_format["contribution_rate"].max())
        fig.update_layout(
            title="Focused clinical decision Rounds generate the strongest engagement",
            height=330,
            margin=dict(l=8, r=24, t=78, b=16),
            xaxis_title="",
            yaxis_title="Average contribution rate",
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        fig.update_yaxes(range=[0, max_rate + 0.10])
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig)
        st.caption(
            "Illustrative results from synthetic historical experiments. "
            + ", ".join(f"{row.round_format}: {row.experiments}" for row in by_format.itertuples())
        )

        st.markdown(
            """
            <div class="soft-card">
            <b>Recommended next step</b><br>
            Run the next focused clinical decision Round in Cerebrovascular. If retained invited users and reactivation
            remain strong, test the same operating loop in Neuro-oncology. Pause broad research roundups for now.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with tab5:
        st.subheader("Estimate the quarterly impact of a validated Round format")
        st.write(
            "Use a transparent planning model to estimate direct registrations, durable retained additions, and the "
            "assumptions that future experiments need to validate."
        )

        selected_format = st.selectbox(
            "Round format to simulate",
            ROUND_FORMATS,
            index=ROUND_FORMATS.index("Focused gray-zone decision"),
        )
        baseline = historical_format_baseline(historical_rounds, selected_format)
        if baseline["has_baseline"]:
            st.caption(
                f"Synthetic historical baseline: {baseline['experiments']} experiments in this format | "
                f"average invite conversion {pct(baseline['invite_conversion'])} | "
                f"estimated retention among converted physicians {pct(baseline['retention_among_converted'])} | "
                f"retained invite yield {pct(baseline['retained_invite_yield'])}."
            )
        else:
            st.caption(
                "Illustrative default assumptions are available because no reliable synthetic historical baseline is available."
            )
        st.caption("Sliders are editable planning assumptions. Use the button to reload the selected format's synthetic baseline.")
        st.caption("Synthetic baseline estimates may be volatile in small samples. Use them as starting assumptions, not forecasts.")
        if st.button("Load selected-format baseline"):
            defaults = baseline_slider_defaults(historical_rounds, selected_format)
            st.session_state["sim_invite_conversion_pct"] = min(max(defaults["invite_conversion_pct"], 0), 60)
            st.session_state["sim_retention_pct"] = min(max(defaults["retention_among_converted_pct"], 0), 100)
            st.rerun()

        c1, c2, c3 = st.columns(3)
        with c1:
            rounds_per_quarter = st.slider("Rounds per quarter", min_value=1, max_value=24, value=12, step=1)
            external_invites = st.slider("External invitations per Round", min_value=1, max_value=40, value=18, step=1)
        with c2:
            invite_conversion_pct = st.slider(
                "Expected external invite conversion",
                min_value=0,
                max_value=60,
                step=1,
                key="sim_invite_conversion_pct",
            )
            retention_pct = st.slider(
                "Expected four-week retention among converted physicians",
                min_value=0,
                max_value=100,
                step=1,
                key="sim_retention_pct",
            )
        with c3:
            anchor_participation_pct = st.slider(
                "Expected anchor contributor participation",
                min_value=0,
                max_value=100,
                value=60,
                step=5,
            )
            st.caption(
                "Anchor participation is an operational discussion-density guardrail, not a growth multiplier."
            )

        invite_conversion = invite_conversion_pct / 100
        retention = retention_pct / 100
        projection = project_growth(rounds_per_quarter, external_invites, invite_conversion, retention)

        k1, k2, k3 = st.columns([1, 1, 1.25])
        k1.metric("Quarterly external invitations", f"{projection['quarterly_external_invitations']:.0f}")
        k2.metric("Expected new registrations per quarter", f"{projection['new_registrations_per_quarter']:.1f}")
        k3.markdown(
            f"""
            <div class="soft-card" style="background:#eef5f2;border:1px solid #b9d8d1;border-left:5px solid #2b7a78;">
            <span class="note">Expected four-week retained additions per quarter</span><br>
            <span style="font-size:2.25rem;font-weight:700;color:#10243f;">{projection['retained_additions_per_quarter']:.1f}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div class="soft-card">
            <b>Formula</b><br>
            <b>Direct registrations</b><br>
            Rounds per quarter x external invitations per Round x expected invite conversion =
            expected new registrations per quarter.<br>
            {rounds_per_quarter} Rounds x {external_invites} invitations x {invite_conversion_pct}% conversion =
            <b>{projection['new_registrations_per_quarter']:.1f}</b> expected new registrations per quarter.
            <br><br>
            <b>Durable additions</b><br>
            Expected new registrations per quarter x expected four-week retention among converted physicians =
            expected four-week retained additions per quarter.<br>
            {projection['new_registrations_per_quarter']:.1f} registrations x {retention_pct}% four-week retention =
            <b>{projection['retained_additions_per_quarter']:.1f}</b> expected four-week retained additions per quarter.
            </div>
            """,
            unsafe_allow_html=True,
        )

        weekly_equivalent = weekly_registration_equivalent(projection["new_registrations_per_quarter"])
        st.markdown(
            f"""
            <div class="soft-card" style="padding:0.75rem 1rem;background:#fffaf4;">
            <b>Contribution to the illustrative portfolio-level growth objective</b><br>
            One validated loop contributes approximately <b>{projection['new_registrations_per_quarter']:.1f}</b>
            new registrations per quarter, equivalent to <b>{weekly_equivalent:.2%}</b> weekly growth against the
            current {CURRENT_COMMUNITY_SIZE}-member base.<br>
            <span class="note">The 6% WoW objective is portfolio-level and requires additional validated formats,
            peer referrals, and sequential expansion. Reactivation supports engagement quality and may strengthen
            referral lift over time.</span><br>
            <span class="note">Referral lift is intentionally not modeled until live experiments establish nomination
            and referral-conversion rates.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        density_label, density_color = discussion_density_label(anchor_participation_pct / 100)
        st.markdown(
            f"""
            <div class="soft-card" style="border-left: 5px solid {density_color};">
            <b>Discussion-density guardrail</b><br>
            {density_label}<br>
            <span class="note">Anchor participation is shown as an operational quality guardrail, not as a proven
            causal multiplier of retained growth.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        scenarios = scenario_projection(rounds_per_quarter, external_invites, invite_conversion, retention)
        scenario_display = scenarios.copy()
        scenario_display["Invite conversion"] = scenario_display["Invite conversion"].map(pct)
        scenario_display["Four-week retention"] = scenario_display["Four-week retention"].map(pct)
        scenario_display["Expected retained additions per quarter"] = scenario_display[
            "Expected retained additions per quarter"
        ].map(lambda value: f"{value:.1f}")
        st.dataframe(scenario_display, hide_index=True, width="stretch")

        scenario_colors = {
            "Conservative": "#d99a8f",
            "Base case": "#2b7a78",
            "Upside": "#78a66a",
        }
        fig = go.Figure(
            go.Bar(
                x=scenarios["Scenario"],
                y=scenarios["Expected retained additions per quarter"],
                marker_color=[scenario_colors[name] for name in scenarios["Scenario"]],
                text=[f"{value:.1f}" for value in scenarios["Expected retained additions per quarter"]],
                textposition="outside",
                hovertemplate="%{x}<br>Retained additions per quarter: %{y:.1f}<extra></extra>",
            )
        )
        fig.update_layout(
            height=300,
            margin=dict(l=8, r=24, t=24, b=16),
            xaxis_title="",
            yaxis_title="Expected four-week retained additions per quarter",
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        fig.update_yaxes(range=[0, max(float(scenarios["Expected retained additions per quarter"].max()) + 5, 5)])
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig)

        with st.expander("Model notes and limitations"):
            st.markdown(
                """
                - Projections are directional.
                - Invitations are assumed to reach distinct external physicians across Rounds.
                - Production use should deduplicate outreach.
                - The team should monitor the remaining reachable physician pool.
                - Assumptions should be recalibrated using live cohort data.
                - Synthetic data only.
                - No clinical decision support.
                """
            )


if __name__ == "__main__":
    main()
