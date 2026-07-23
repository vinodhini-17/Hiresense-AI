"""Plotly dashboard components for interview results."""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import streamlit as st

from modules.utils import (
    SCORE_KEYS,
    average_scores,
    best_score,
    collect_strengths_weak_areas,
)


def render_metric_cards(evaluations: list[dict[str, Any]]) -> None:
    scores = average_scores(evaluations)
    best = best_score(evaluations)

    metrics_row1 = [
        ("🎯", "Overall", scores["overall"], "green", "emerald"),
        ("💬", "Communication", scores.get("communication", 0), "green", "emerald"),
        ("🧠", "Understanding", scores.get("understanding", 0), "indigo", "indigo"),
        ("⚡", "Logic", scores.get("logic", 0), "amber", "amber"),
    ]
    metrics_row2 = [
        ("👑", "Ownership", scores.get("ownership", 0), "green", "emerald"),
        ("🛡️", "Confidence", scores.get("confidence", 0), "indigo", "indigo"),
        ("🛠️", "Problem Solving", scores.get("problem_solving", 0), "green", "emerald"),
        ("🏆", "Best Score", best, "amber", "amber"),
    ]

    for row in [metrics_row1, metrics_row2]:
        cols = st.columns(4)
        for col, (icon, label, value, val_color, card_color) in zip(cols, row):
            with col:
                st.markdown(
                    f"<div class='metric-card-custom {card_color}'>"
                    f"<span class='mc-icon'>{icon}</span>"
                    f"<div class='mc-label'>{label}</div>"
                    f"<div class='mc-value {val_color}'>{value:.1f}%</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )


_CHART_FONT = dict(family="Inter, -apple-system, sans-serif", color="#e2e8f0")
_PAPER_BG = "rgba(0,0,0,0)"
_PLOT_BG = "rgba(30, 41, 59, 0.3)"
_GRID_COLOR = "rgba(148, 163, 184, 0.08)"


def render_radar_chart(evaluations: list[dict[str, Any]]) -> None:
    scores = average_scores(evaluations)
    categories = ["Communication", "Understanding", "Logic", "Problem Solving", "Ownership", "Confidence"]
    values = [
        scores.get("communication", 0),
        scores.get("understanding", 0),
        scores.get("logic", 0),
        scores.get("problem_solving", 0),
        scores.get("ownership", 0),
        scores.get("confidence", 0),
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=values + [values[0]],
            theta=categories + [categories[0]],
            fill="toself",
            name="Performance",
            line=dict(color="#10b981", width=2),
            fillcolor="rgba(16, 185, 129, 0.15)",
            marker=dict(size=6, color="#10b981"),
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                gridcolor=_GRID_COLOR,
                tickfont=dict(size=10, color="#475569"),
            ),
            angularaxis=dict(
                gridcolor=_GRID_COLOR,
                tickfont=dict(size=11, color="#94a3b8"),
            ),
            bgcolor="rgba(0,0,0,0)",
        ),
        showlegend=False,
        margin=dict(l=40, r=40, t=60, b=40),
        paper_bgcolor=_PAPER_BG,
        plot_bgcolor=_PAPER_BG,
        font=_CHART_FONT,
        title=dict(
            text="Skill Radar",
            font=dict(size=16, color="#f1f5f9", family="Inter, sans-serif"),
            x=0.5,
        ),
    )
    st.plotly_chart(fig, use_container_width=True)


def render_gauge_chart(evaluations: list[dict[str, Any]]) -> None:
    scores = average_scores(evaluations)
    overall = scores["overall"]

    if overall >= 75:
        bar_color = "#10b981"
    elif overall >= 50:
        bar_color = "#f59e0b"
    else:
        bar_color = "#f43f5e"

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=overall,
            number={"suffix": "%", "font": {"color": bar_color, "size": 42}},
            title={"text": "Overall Score", "font": {"color": "#f1f5f9", "size": 16}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#475569", "tickfont": {"color": "#475569"}},
                "bar": {"color": bar_color, "thickness": 0.75},
                "bgcolor": "rgba(30, 41, 59, 0.3)",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": "rgba(244, 63, 94, 0.08)"},
                    {"range": [50, 75], "color": "rgba(245, 158, 11, 0.08)"},
                    {"range": [75, 100], "color": "rgba(16, 185, 129, 0.08)"},
                ],
            },
        )
    )
    fig.update_layout(
        margin=dict(l=20, r=20, t=60, b=20),
        paper_bgcolor=_PAPER_BG,
        font=_CHART_FONT,
    )
    st.plotly_chart(fig, use_container_width=True)

def render_score_trend(evaluations: list[dict[str, Any]]) -> None:
    if not evaluations:
        return
    
    rounds = [f"Q{i+1}" for i in range(len(evaluations))]
    overalls = [e.get("overall", 0) for e in evaluations]
    techs = [e.get("understanding", 0) for e in evaluations]
    probs = [e.get("problem_solving", 0) for e in evaluations]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=rounds, y=overalls, mode="lines+markers", name="Overall", line=dict(color="#10b981", width=3)))
    fig.add_trace(go.Scatter(x=rounds, y=techs, mode="lines", name="Understanding", line=dict(color="#6366f1", width=2, dash="dot")))
    fig.add_trace(go.Scatter(x=rounds, y=probs, mode="lines", name="Problem Solving", line=dict(color="#f59e0b", width=2, dash="dash")))
    
    fig.update_layout(
        title=dict(text="Score Progression", font=dict(size=16, color="#f1f5f9"), x=0.5),
        paper_bgcolor=_PAPER_BG,
        plot_bgcolor=_PLOT_BG,
        font=_CHART_FONT,
        xaxis=dict(gridcolor=_GRID_COLOR, showgrid=False),
        yaxis=dict(gridcolor=_GRID_COLOR, range=[0, 100]),
        margin=dict(l=20, r=20, t=60, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig, use_container_width=True)


def render_weak_skills_chart(evaluations: list[dict[str, Any]]) -> None:
    _, weak_areas = collect_strengths_weak_areas(evaluations)
    if not weak_areas:
        st.info("No weak skills identified yet.")
        return

    counts: dict[str, int] = {}
    for area in weak_areas:
        counts[area] = counts.get(area, 0) + 1

    labels = list(counts.keys())[:8]
    values = [counts[label] for label in labels]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            orientation="h",
            marker=dict(
                color=values,
                colorscale=[[0, "#f59e0b"], [1, "#f43f5e"]],
                cornerradius=6,
            ),
        )
    )
    fig.update_layout(
        title=dict(
            text="Areas Needing Improvement",
            font=dict(size=16, color="#f1f5f9"),
            x=0.5,
        ),
        paper_bgcolor=_PAPER_BG,
        plot_bgcolor=_PLOT_BG,
        font=_CHART_FONT,
        xaxis=dict(gridcolor=_GRID_COLOR, zeroline=False),
        yaxis=dict(gridcolor=_GRID_COLOR),
        margin=dict(l=20, r=20, t=60, b=20),
        bargap=0.3,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_strengths_weak_areas(evaluations: list[dict[str, Any]]) -> None:
    strengths, weak_areas = collect_strengths_weak_areas(evaluations)
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            "<div class='section-header'>"
            "<div class='section-icon'>💪</div>"
            "<div class='section-title' style='font-size:1.1rem'>Strengths</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        if strengths:
            st.markdown(
                " ".join(f"<span class='badge-emerald'>{item}</span>" for item in strengths),
                unsafe_allow_html=True,
            )
        else:
            st.info("No strengths recorded yet.")

    with col2:
        st.markdown(
            "<div class='section-header'>"
            "<div class='section-icon'>🔧</div>"
            "<div class='section-title' style='font-size:1.1rem'>Areas to Improve</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        if weak_areas:
            st.markdown(
                " ".join(f"<span class='badge-rose'>{item}</span>" for item in weak_areas),
                unsafe_allow_html=True,
            )
        else:
            st.info("No weak areas recorded yet.")


def render_learning_roadmap(roadmap_data: dict[str, Any]) -> None:
    st.markdown(
        "<div class='section-header'>"
        "<div class='section-icon'>🗺️</div>"
        "<div><div class='section-title'>Learning Roadmap</div>"
        "<div class='section-subtitle'>Personalized plan to level up your skills</div></div>"
        "</div>",
        unsafe_allow_html=True,
    )
    summary = roadmap_data.get("summary", "")
    if summary:
        st.markdown(
            f"<div class='card'><div style='color:#cbd5e1; line-height:1.7'>{summary}</div></div>",
            unsafe_allow_html=True,
        )

    priority_skills = roadmap_data.get("priority_skills", [])
    if priority_skills:
        st.markdown(
            "<div style='margin: 1rem 0 0.5rem; color:#94a3b8; font-size:0.72rem; "
            "font-weight:700; text-transform:uppercase; letter-spacing:0.1em'>🎯 Priority Skills</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            " ".join(f"<span class='badge-amber'>{skill}</span>" for skill in priority_skills),
            unsafe_allow_html=True,
        )

    weekly = roadmap_data.get("weekly_roadmap", [])
    if weekly:
        st.markdown(
            "<div style='margin: 1.5rem 0 0.75rem; color:#94a3b8; font-size:0.72rem; "
            "font-weight:700; text-transform:uppercase; letter-spacing:0.1em'>📅 Weekly Plan</div>",
            unsafe_allow_html=True,
        )
        for week in weekly:
            week_num = week.get("week", "")
            focus = week.get("focus", "")
            tasks = week.get("tasks", [])
            tasks_html = "".join(f"<div style='color:#94a3b8; font-size:0.88rem; margin-top:0.2rem'>• {t}</div>" for t in tasks)
            st.markdown(
                f"<div class='timeline-item'>"
                f"<div class='timeline-title'>Week {week_num}: {focus}</div>"
                f"<div class='timeline-desc'>{tasks_html}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

    resources = roadmap_data.get("resources", [])
    if resources:
        st.markdown(
            "<div style='margin: 1rem 0 0.5rem; color:#94a3b8; font-size:0.72rem; "
            "font-weight:700; text-transform:uppercase; letter-spacing:0.1em'>📚 Resources</div>",
            unsafe_allow_html=True,
        )
        for resource in resources:
            st.markdown(f"<div class='mini-card'>📖 {resource}</div>", unsafe_allow_html=True)

    milestones = roadmap_data.get("milestones", [])
    if milestones:
        st.markdown(
            "<div style='margin: 1rem 0 0.5rem; color:#94a3b8; font-size:0.72rem; "
            "font-weight:700; text-transform:uppercase; letter-spacing:0.1em'>🏁 Milestones</div>",
            unsafe_allow_html=True,
        )
        for milestone in milestones:
            title = milestone.get("title", "Milestone")
            description = milestone.get("description", "")
            timeline = milestone.get("timeline_weeks", "")
            milestone_resources = milestone.get("resources", [])
            timeline_text = f" ({timeline} weeks)" if timeline else ""
            resources_text = ""
            if milestone_resources:
                resources_text = (
                    f"<div style='margin-top:0.4rem; font-size:0.78rem; color:#64748b'>"
                    f"Resources: {', '.join(milestone_resources)}</div>"
                )
            st.markdown(
                f"<div class='timeline-item'>"
                f"<div class='timeline-title'>{title}{timeline_text}</div>"
                f"<div class='timeline-desc'>{description}{resources_text}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

    practice_plan = roadmap_data.get("practice_plan", [])
    if practice_plan:
        st.markdown(
            "<div style='margin: 1rem 0 0.5rem; color:#94a3b8; font-size:0.72rem; "
            "font-weight:700; text-transform:uppercase; letter-spacing:0.1em'>🏋️ Practice Plan</div>",
            unsafe_allow_html=True,
        )
        for item in practice_plan:
            st.markdown(f"<div class='mini-card'>🎯 {item}</div>", unsafe_allow_html=True)


def render_summary(summary_data: dict[str, Any]) -> None:
    st.markdown(
        "<div class='section-header'>"
        "<div class='section-icon'>📋</div>"
        "<div><div class='section-title'>Executive Summary</div>"
        "<div class='section-subtitle'>AI-generated assessment of your interview performance</div></div>"
        "</div>",
        unsafe_allow_html=True,
    )

    executive = summary_data.get("executive_summary", "")
    if executive:
        st.markdown(
            f"<div class='card'><div style='color:#cbd5e1; line-height:1.7'>{executive}</div></div>",
            unsafe_allow_html=True,
        )

    recommendation = summary_data.get("hiring_recommendation", "Maybe")
    rec_color = "#10b981" if recommendation in ("Yes", "Strong Yes") else (
        "#f59e0b" if recommendation == "Maybe" else "#f43f5e"
    )
    st.markdown(
        f"<div class='metric-card-custom emerald' style='text-align:center; margin:1rem 0'>"
        f"<div class='mc-label'>Hiring Recommendation</div>"
        f"<div class='mc-value' style='color:{rec_color}; font-size:1.8rem'>{recommendation}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    top_strengths = summary_data.get("top_strengths", [])
    critical_gaps = summary_data.get("critical_gaps", [])
    next_steps = summary_data.get("next_steps", [])

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Top Strengths**")
        if top_strengths:
            for item in top_strengths:
                st.markdown(f"<div class='mini-card'>✅ {item}</div>", unsafe_allow_html=True)
        else:
            st.caption("None recorded.")
    with col2:
        st.markdown("**Critical Gaps**")
        if critical_gaps:
            for item in critical_gaps:
                st.markdown(f"<div class='mini-card'>⚠️ {item}</div>", unsafe_allow_html=True)
        else:
            st.caption("None recorded.")

    if next_steps:
        st.markdown(
            "<div style='margin: 1rem 0 0.5rem; color:#94a3b8; font-size:0.72rem; "
            "font-weight:700; text-transform:uppercase; letter-spacing:0.1em'>🚀 Recommended Next Steps</div>",
            unsafe_allow_html=True,
        )
        for item in next_steps:
            st.markdown(f"<div class='mini-card'>→ {item}</div>", unsafe_allow_html=True)


def render_interview_history(history: list[dict[str, Any]]) -> None:
    st.markdown(
        "<div class='section-header'>"
        "<div class='section-icon'>📜</div>"
        "<div><div class='section-title'>Interview History</div>"
        "<div class='section-subtitle'>Previous sessions from Supabase</div></div>"
        "</div>",
        unsafe_allow_html=True,
    )
    if not history:
        st.info("No persisted interview history yet.")
        return

    for session in history:
        company = session.get("company", "N/A")
        role = session.get("role", "N/A")
        status = session.get("status", "unknown")
        created = session.get("created_at", "")[:10]
        difficulty = session.get("difficulty", "")

        status_class = "status-ok" if status == "completed" else "status-warn"
        st.markdown(
            f"<div class='history-card'>"
            f"<div style='flex:1'>"
            f"<div style='color:#f1f5f9; font-weight:700'>{company}</div>"
            f"<div style='color:#94a3b8; font-size:0.85rem'>{role}</div>"
            f"</div>"
            f"<span class='badge-indigo'>{difficulty}</span>"
            f"<span class='{status_class}'>{status}</span>"
            f"<span style='color:#475569; font-size:0.78rem'>{created}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )


def render_full_dashboard(
    evaluations: list[dict[str, Any]],
    summary_data: dict[str, Any],
    roadmap_data: dict[str, Any],
    history: list[dict[str, Any]] | None = None,
) -> None:
    """Render complete results dashboard."""
    render_metric_cards(evaluations)
    st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        render_radar_chart(evaluations)
    with chart_col2:
        render_gauge_chart(evaluations)
    
    st.divider()
    render_score_trend(evaluations)
    render_weak_skills_chart(evaluations)
    st.divider()
    render_strengths_weak_areas(evaluations)
    st.divider()
    render_summary(summary_data)
    st.divider()
    render_learning_roadmap(roadmap_data)
    if history is not None:
        st.divider()
        render_interview_history(history)
