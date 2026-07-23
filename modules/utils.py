"""Shared utilities for HireSense AI."""

from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = ROOT_DIR / "uploads"
REPORTS_DIR = ROOT_DIR / "reports"
TEMP_DIR = ROOT_DIR / "temp"
ASSETS_DIR = ROOT_DIR / "assets"

for directory in (UPLOADS_DIR, REPORTS_DIR, TEMP_DIR, ASSETS_DIR):
    directory.mkdir(parents=True, exist_ok=True)

from modules.companies import get_all_company_names, get_company_profile

COMPANY_OPTIONS = get_all_company_names() + ["Custom"]

ROLE_OPTIONS = [
    "Software Engineer",
    "Backend Engineer",
    "Frontend Engineer",
    "Full Stack Engineer",
    "Data Scientist",
    "ML Engineer",
    "DevOps Engineer",
    "Product Manager",
    "Custom",
]

INTERVIEW_LENGTH_OPTIONS = {
    "Short (3 questions)": 3,
    "Standard (5 questions)": 5,
    "Extended (8 questions)": 8,
    "Deep Dive (10 questions)": 10,
}

SCORE_KEYS = [
    "overall",
    "understanding",
    "logic",
    "ownership",
    "communication",
    "confidence",
    "problem_solving",
]


def init_session_state() -> None:
    """Initialize Streamlit session state defaults."""
    defaults: dict[str, Any] = {
        "step": "home",
        "user_email": "",
        "resume_path": "",
        "resume_data": {},
        "company": "",
        "company_choice": "Google",
        "custom_company": "",
        "role": "",
        "role_choice": "Software Engineer",
        "custom_role": "",
        "difficulty": "Medium",
        "interview_length": 5,
        "interview_mode": "Voice",
        "session_id": "",
        "questions": [],
        "current_question_index": 0,
        "answers": [],
        "evaluations": [],
        "question_history": [],
        "follow_up_pending": False,
        "current_follow_up": "",
        "interview_complete": False,
        "summary_data": {},
        "roadmap_data": {},
        "last_audio_path": "",
        "last_spoken_question": "",
        "transcript": "",
        "config_errors": [],
        "interview_started_at": 0.0,
        "question_started_at": 0.0,
        "answer_submitted": False,
        "show_evaluation": False,
        "last_evaluation": {},
        "report_path": "",
        "supabase_history": [],
        "hr_notes_timeline": [],
        "tab_switches": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def new_session_id() -> str:
    return str(uuid.uuid4())


def timestamp_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_uploaded_file(uploaded_file) -> str:
    """Persist uploaded resume and return file path."""
    safe_name = re.sub(r"[^\w.\-]", "_", uploaded_file.name)
    destination = UPLOADS_DIR / f"{new_session_id()}_{safe_name}"
    destination.write_bytes(uploaded_file.getbuffer())
    return str(destination)


def extract_json_from_text(text: str) -> dict[str, Any]:
    """Parse JSON from model output, including fenced code blocks."""
    text = text.strip()
    if not text:
        return {}

    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
    return {}


def clamp_score(value: Any, default: float = 0.0) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.0, min(100.0, score))


def average_scores(evaluations: list[dict[str, Any]]) -> dict[str, float]:
    if not evaluations:
        return {key: 0.0 for key in SCORE_KEYS}

    totals = {key: 0.0 for key in SCORE_KEYS}
    for evaluation in evaluations:
        for key in SCORE_KEYS:
            totals[key] += clamp_score(evaluation.get(key, 0))

    count = len(evaluations)
    return {key: round(totals[key] / count, 1) for key in SCORE_KEYS}


def best_score(evaluations: list[dict[str, Any]], key: str = "overall") -> float:
    if not evaluations:
        return 0.0
    return max(clamp_score(item.get(key, 0)) for item in evaluations)


def collect_strengths_weak_areas(evaluations: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    weak_areas: list[str] = []
    for evaluation in evaluations:
        for item in evaluation.get("strengths", []):
            if item and item not in strengths:
                strengths.append(str(item))
        for item in evaluation.get("weak_areas", []):
            if item and item not in weak_areas:
                weak_areas.append(str(item))
    return strengths[:8], weak_areas[:8]


def format_elapsed(seconds: float) -> str:
    seconds = max(0, int(seconds))
    minutes, secs = divmod(seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


def resolve_company() -> str:
    choice = st.session_state.get("company_choice", "")
    if choice == "Custom" or not choice:
        return st.session_state.get("custom_company", "").strip() or "Custom Company"
    return choice


def resolve_role() -> str:
    if st.session_state.get("role_choice") == "Custom":
        return st.session_state.get("custom_role", "").strip() or "Custom Role"
    return st.session_state.get("role_choice", "")


import time

_FACE_MESH = None
_FACE_MESH_LOCK = threading.Lock()

def inject_custom_css() -> None:
    st.markdown(
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">',
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        /* ─── BASE & TYPOGRAPHY ─── */
        *, *::before, *::after { box-sizing: border-box; }
        .stApp, .stApp * { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important; }
        .stApp {
            background: linear-gradient(135deg, #06080f 0%, #0b1120 25%, #0f172a 50%, #0d1321 75%, #080d18 100%);
            color: #e2e8f0;
        }
        .stApp::before {
            content: '';
            position: fixed;
            top: 0; left: 0; width: 100%; height: 100%;
            background:
                radial-gradient(ellipse 80% 50% at 20% 20%, rgba(16, 185, 129, 0.04) 0%, transparent 60%),
                radial-gradient(ellipse 60% 40% at 80% 80%, rgba(99, 102, 241, 0.04) 0%, transparent 60%);
            pointer-events: none;
            z-index: 0;
        }

        /* ─── SIDEBAR ─── */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0c1425 0%, #0f172a 40%, #111b2e 100%) !important;
            border-right: none !important;
            box-shadow: 4px 0 24px rgba(0, 0, 0, 0.4);
        }
        section[data-testid="stSidebar"]::before {
            content: '';
            position: absolute;
            top: 0; right: 0; width: 2px; height: 100%;
            background: linear-gradient(180deg, #10b981 0%, #6366f1 50%, #10b981 100%);
            opacity: 0.6;
        }
        section[data-testid="stSidebar"] .stButton > button {
            background: rgba(255, 255, 255, 0.03) !important;
            border: 1px solid rgba(255, 255, 255, 0.06) !important;
            color: #94a3b8 !important;
            border-radius: 12px !important;
            font-weight: 500 !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            text-align: left !important;
            padding: 0.6rem 1rem !important;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(16, 185, 129, 0.08) !important;
            border-color: rgba(16, 185, 129, 0.25) !important;
            color: #e2e8f0 !important;
            transform: translateX(4px);
            box-shadow: 0 0 20px rgba(16, 185, 129, 0.1) !important;
        }

        /* ─── HERO ─── */
        .hero-title {
            font-size: 3.2rem;
            font-weight: 900;
            letter-spacing: -0.03em;
            line-height: 1.1;
            background: linear-gradient(135deg, #f0fdf4 0%, #10b981 40%, #6366f1 80%, #a78bfa 100%);
            background-size: 200% 200%;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 0.75rem;
            animation: fadeInUp 0.8s ease-out, gradientShift 6s ease infinite;
        }
        .hero-subtitle {
            font-size: 1.2rem;
            color: #94a3b8;
            line-height: 1.7;
            margin-bottom: 2rem;
            max-width: 650px;
            animation: fadeInUp 0.8s ease-out 0.15s both;
        }

        /* ─── CARDS ─── */
        .card {
            background: rgba(30, 41, 59, 0.45);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(148, 163, 184, 0.08);
            border-radius: 20px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1rem;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.03);
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        .card::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: linear-gradient(90deg, transparent, #10b981, #6366f1, transparent);
            opacity: 0;
            transition: opacity 0.4s ease;
        }
        .card:hover {
            transform: translateY(-4px);
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3), 0 0 40px rgba(16, 185, 129, 0.06);
            border-color: rgba(16, 185, 129, 0.15);
        }
        .card:hover::before { opacity: 1; }

        /* ─── FEATURE CARDS (HOME) ─── */
        .feature-card {
            background: rgba(30, 41, 59, 0.35);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(148, 163, 184, 0.06);
            border-radius: 24px;
            padding: 2rem 1.75rem;
            text-align: center;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        .feature-card::after {
            content: '';
            position: absolute;
            top: -50%; left: -50%; width: 200%; height: 200%;
            background: radial-gradient(circle, rgba(16, 185, 129, 0.06) 0%, transparent 60%);
            opacity: 0;
            transition: opacity 0.5s ease;
        }
        .feature-card:hover { transform: translateY(-6px) scale(1.01); border-color: rgba(16, 185, 129, 0.2); }
        .feature-card:hover::after { opacity: 1; }
        .feature-icon {
            font-size: 2.5rem;
            display: block;
            margin-bottom: 1rem;
            filter: drop-shadow(0 0 12px rgba(16, 185, 129, 0.3));
        }
        .feature-step {
            color: #10b981;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            margin-bottom: 0.5rem;
        }
        .feature-title {
            color: #f1f5f9;
            font-size: 1.4rem;
            font-weight: 700;
            margin-bottom: 0.6rem;
        }
        .feature-desc {
            color: #94a3b8;
            font-size: 0.92rem;
            line-height: 1.6;
        }

        /* ─── STAT BAR ─── */
        .stats-bar {
            display: flex;
            justify-content: center;
            gap: 3rem;
            padding: 1.5rem 0;
            margin: 2rem 0;
            border-top: 1px solid rgba(148, 163, 184, 0.08);
            border-bottom: 1px solid rgba(148, 163, 184, 0.08);
            animation: fadeInUp 0.8s ease-out 0.4s both;
        }
        .stat-item { text-align: center; }
        .stat-value {
            font-size: 1.6rem;
            font-weight: 800;
            color: #10b981;
            display: block;
        }
        .stat-label {
            font-size: 0.78rem;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-top: 0.2rem;
        }

        /* ─── METRIC CARDS ─── */
        .metric-label {
            color: #64748b;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            font-weight: 600;
        }
        .metric-value {
            color: #10b981;
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
        }
        .metric-card-custom {
            background: rgba(30, 41, 59, 0.4);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(148, 163, 184, 0.06);
            border-radius: 18px;
            padding: 1.25rem 1.5rem;
            position: relative;
            overflow: hidden;
            transition: all 0.3s ease;
        }
        .metric-card-custom::before {
            content: '';
            position: absolute;
            bottom: 0; left: 0; right: 0; height: 3px;
        }
        .metric-card-custom.emerald::before { background: linear-gradient(90deg, #10b981, #34d399); }
        .metric-card-custom.indigo::before { background: linear-gradient(90deg, #6366f1, #818cf8); }
        .metric-card-custom.amber::before { background: linear-gradient(90deg, #f59e0b, #fbbf24); }
        .metric-card-custom.rose::before { background: linear-gradient(90deg, #f43f5e, #fb7185); }
        .metric-card-custom:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
        }
        .mc-icon { font-size: 1.5rem; margin-bottom: 0.5rem; display: block; }
        .mc-label { color: #64748b; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em; font-weight: 600; }
        .mc-value { color: #f1f5f9; font-size: 1.6rem; font-weight: 800; margin: 0.25rem 0; }
        .mc-value.green { color: #10b981; }
        .mc-value.indigo { color: #818cf8; }
        .mc-value.amber { color: #fbbf24; }
        .mc-value.rose { color: #fb7185; }

        /* ─── BADGES ─── */
        .badge-emerald {
            display: inline-block;
            background: rgba(16, 185, 129, 0.1);
            color: #34d399;
            border: 1px solid rgba(16, 185, 129, 0.2);
            border-radius: 999px;
            padding: 0.3rem 0.85rem;
            font-size: 0.82rem;
            font-weight: 500;
            margin: 0.2rem;
            transition: all 0.25s ease;
        }
        .badge-emerald:hover {
            background: rgba(16, 185, 129, 0.2);
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.15);
        }
        .badge-indigo {
            display: inline-block;
            background: rgba(99, 102, 241, 0.1);
            color: #a5b4fc;
            border: 1px solid rgba(99, 102, 241, 0.2);
            border-radius: 999px;
            padding: 0.3rem 0.85rem;
            font-size: 0.82rem;
            font-weight: 500;
            margin: 0.2rem;
            transition: all 0.25s ease;
        }
        .badge-indigo:hover {
            background: rgba(99, 102, 241, 0.2);
            transform: translateY(-1px);
        }
        .badge-amber {
            display: inline-block;
            background: rgba(245, 158, 11, 0.1);
            color: #fbbf24;
            border: 1px solid rgba(245, 158, 11, 0.2);
            border-radius: 999px;
            padding: 0.3rem 0.85rem;
            font-size: 0.82rem;
            font-weight: 500;
            margin: 0.2rem;
            transition: all 0.25s ease;
        }
        .badge-rose {
            display: inline-block;
            background: rgba(244, 63, 94, 0.1);
            color: #fb7185;
            border: 1px solid rgba(244, 63, 94, 0.2);
            border-radius: 999px;
            padding: 0.3rem 0.85rem;
            font-size: 0.82rem;
            font-weight: 500;
            margin: 0.2rem;
        }

        /* ─── INTERVIEW SPEECH BUBBLE ─── */
        .speech-bubble {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.08), rgba(99, 102, 241, 0.06));
            border: 1px solid rgba(16, 185, 129, 0.15);
            border-radius: 20px 20px 20px 4px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1.5rem;
            position: relative;
            animation: fadeInUp 0.5s ease-out;
        }
        .speech-bubble .bubble-label {
            color: #10b981;
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 0.5rem;
            display: block;
        }
        .speech-bubble .bubble-text {
            color: #e2e8f0;
            font-size: 1.05rem;
            line-height: 1.7;
        }
        .speech-bubble::after {
            content: '';
            position: absolute;
            bottom: -6px; left: 20px;
            width: 12px; height: 12px;
            background: rgba(16, 185, 129, 0.08);
            border-bottom: 1px solid rgba(16, 185, 129, 0.15);
            border-left: 1px solid rgba(16, 185, 129, 0.15);
            transform: rotate(-45deg);
        }

        /* ─── TIMER DISPLAY ─── */
        .timer-card {
            background: rgba(30, 41, 59, 0.35);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(148, 163, 184, 0.06);
            border-radius: 14px;
            padding: 0.75rem 1.25rem;
            text-align: center;
        }
        .timer-label {
            font-size: 0.65rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: #64748b;
            font-weight: 600;
        }
        .timer-value {
            font-size: 1.4rem;
            font-weight: 800;
            color: #f1f5f9;
            font-variant-numeric: tabular-nums;
        }

        /* ─── PROFILE CARD ─── */
        .profile-card {
            background: rgba(30, 41, 59, 0.4);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(148, 163, 184, 0.06);
            border-radius: 24px;
            padding: 2rem;
            margin-bottom: 1.5rem;
            position: relative;
            overflow: hidden;
            animation: fadeInUp 0.6s ease-out;
        }
        .profile-card::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0; height: 3px;
            background: linear-gradient(90deg, #10b981, #6366f1, #f59e0b);
        }
        .profile-name {
            font-size: 1.5rem;
            font-weight: 800;
            color: #f1f5f9;
            margin-bottom: 0.25rem;
        }
        .profile-section-title {
            color: #94a3b8;
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin: 1rem 0 0.5rem;
        }

        /* ─── MINI CARDS ─── */
        .mini-card {
            background: rgba(30, 41, 59, 0.3);
            border: 1px solid rgba(148, 163, 184, 0.06);
            border-radius: 12px;
            padding: 0.75rem 1rem;
            margin-bottom: 0.5rem;
            font-size: 0.9rem;
            color: #cbd5e1;
            transition: all 0.25s ease;
        }
        .mini-card:hover {
            background: rgba(30, 41, 59, 0.5);
            border-color: rgba(16, 185, 129, 0.15);
        }

        /* ─── CONFIG PREVIEW ─── */
        .config-preview {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.05), rgba(99, 102, 241, 0.04));
            border: 1px solid rgba(16, 185, 129, 0.12);
            border-radius: 20px;
            padding: 1.5rem 1.75rem;
            margin: 1.5rem 0;
            animation: fadeInUp 0.5s ease-out;
        }
        .config-preview-title {
            color: #10b981;
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 0.75rem;
        }
        .config-row {
            display: flex;
            justify-content: space-between;
            padding: 0.4rem 0;
            border-bottom: 1px solid rgba(148, 163, 184, 0.05);
        }
        .config-row:last-child { border-bottom: none; }
        .config-key { color: #64748b; font-size: 0.85rem; }
        .config-val { color: #e2e8f0; font-size: 0.85rem; font-weight: 600; }

        /* ─── ROADMAP TIMELINE ─── */
        .timeline-item {
            position: relative;
            padding-left: 2rem;
            padding-bottom: 1.5rem;
            border-left: 2px solid rgba(16, 185, 129, 0.2);
            margin-left: 0.5rem;
        }
        .timeline-item::before {
            content: '';
            position: absolute;
            left: -6px; top: 4px;
            width: 10px; height: 10px;
            border-radius: 50%;
            background: #10b981;
            box-shadow: 0 0 12px rgba(16, 185, 129, 0.4);
        }
        .timeline-title {
            color: #f1f5f9;
            font-weight: 700;
            font-size: 0.95rem;
            margin-bottom: 0.3rem;
        }
        .timeline-desc {
            color: #94a3b8;
            font-size: 0.88rem;
            line-height: 1.6;
        }

        /* ─── HISTORY CARD ─── */
        .history-card {
            background: rgba(30, 41, 59, 0.35);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(148, 163, 184, 0.06);
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 0.75rem;
            display: flex;
            align-items: center;
            gap: 1rem;
            transition: all 0.3s ease;
        }
        .history-card:hover {
            transform: translateX(4px);
            border-color: rgba(16, 185, 129, 0.15);
        }

        /* ─── SECTION HEADER ─── */
        .section-header {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            margin-bottom: 1.5rem;
            padding-bottom: 0.75rem;
            border-bottom: 1px solid rgba(148, 163, 184, 0.06);
        }
        .section-icon {
            font-size: 1.5rem;
            width: 44px; height: 44px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(16, 185, 129, 0.1);
            border-radius: 12px;
        }
        .section-title {
            font-size: 1.3rem;
            font-weight: 800;
            color: #f1f5f9;
            letter-spacing: -0.01em;
        }
        .section-subtitle {
            font-size: 0.85rem;
            color: #64748b;
        }

        /* ─── SIDEBAR BRANDING ─── */
        .sidebar-brand {
            text-align: center;
            padding: 0.5rem 0 1rem;
        }
        .sidebar-brand-icon {
            font-size: 2.2rem;
            display: block;
            margin-bottom: 0.4rem;
            filter: drop-shadow(0 0 16px rgba(16, 185, 129, 0.4));
        }
        .sidebar-brand-name {
            font-size: 1.3rem;
            font-weight: 800;
            background: linear-gradient(135deg, #10b981, #6366f1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        .sidebar-brand-tag {
            font-size: 0.7rem;
            color: #475569;
            text-transform: uppercase;
            letter-spacing: 0.15em;
            margin-top: 0.15rem;
        }
        .sidebar-stats {
            background: rgba(16, 185, 129, 0.05);
            border: 1px solid rgba(16, 185, 129, 0.1);
            border-radius: 14px;
            padding: 0.85rem 1rem;
            margin-top: 0.5rem;
        }
        .sidebar-stat-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.3rem 0;
        }
        .sidebar-stat-label { color: #64748b; font-size: 0.78rem; }
        .sidebar-stat-value { color: #10b981; font-weight: 700; font-size: 0.9rem; }
        .sidebar-footer {
            text-align: center;
            padding: 1rem 0 0.5rem;
            border-top: 1px solid rgba(148, 163, 184, 0.06);
        }
        .sidebar-footer-text {
            font-size: 0.65rem;
            color: #334155;
            letter-spacing: 0.05em;
        }

        /* ─── STATUS INDICATORS ─── */
        .status-ok { color: #34d399; font-weight: 600; }
        .status-warn { color: #fbbf24; font-weight: 600; }
        .status-error { color: #f87171; font-weight: 600; }

        /* ─── STREAMLIT OVERRIDES ─── */
        div[data-testid="stMetricValue"] { color: #10b981 !important; font-weight: 700 !important; }
        div[data-testid="stMetricLabel"] { color: #64748b !important; text-transform: uppercase !important; font-size: 0.72rem !important; letter-spacing: 0.08em !important; }
        .stButton > button {
            border-radius: 12px !important;
            font-weight: 600 !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            letter-spacing: 0.01em;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #059669, #10b981) !important;
            border: none !important;
            box-shadow: 0 4px 16px rgba(16, 185, 129, 0.25) !important;
        }
        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #047857, #059669) !important;
            box-shadow: 0 8px 24px rgba(16, 185, 129, 0.35) !important;
            transform: translateY(-1px) !important;
        }
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea,
        .stSelectbox > div > div {
            background: rgba(30, 41, 59, 0.4) !important;
            border: 1px solid rgba(148, 163, 184, 0.1) !important;
            border-radius: 12px !important;
            color: #e2e8f0 !important;
            transition: border-color 0.3s ease !important;
        }
        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: rgba(16, 185, 129, 0.4) !important;
            box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.1) !important;
        }
        .stProgress > div > div > div > div {
            background: linear-gradient(90deg, #10b981, #6366f1) !important;
            border-radius: 999px !important;
        }
        .stExpander {
            background: rgba(30, 41, 59, 0.3) !important;
            border: 1px solid rgba(148, 163, 184, 0.06) !important;
            border-radius: 14px !important;
        }
        div[data-testid="stExpander"] details {
            border: none !important;
        }
        hr {
            border-color: rgba(148, 163, 184, 0.08) !important;
        }

        /* ─── STEP PROGRESS INDICATOR ─── */
        .step-progress {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0;
            padding: 1rem 0 1.5rem;
            animation: fadeInUp 0.5s ease-out;
        }
        .step-item {
            display: flex;
            align-items: center;
            gap: 0;
        }
        .step-dot {
            width: 38px; height: 38px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
            font-weight: 700;
            transition: all 0.3s ease;
            position: relative;
        }
        .step-dot.completed {
            background: linear-gradient(135deg, #059669, #10b981);
            color: #fff;
            box-shadow: 0 0 16px rgba(16, 185, 129, 0.3);
        }
        .step-dot.active {
            background: linear-gradient(135deg, #6366f1, #818cf8);
            color: #fff;
            box-shadow: 0 0 20px rgba(99, 102, 241, 0.4);
            animation: pulseGlow 2s ease-in-out infinite;
        }
        .step-dot.upcoming {
            background: rgba(51, 65, 85, 0.5);
            color: #475569;
            border: 1px solid rgba(148, 163, 184, 0.1);
        }
        .step-label {
            font-size: 0.68rem;
            font-weight: 600;
            margin-top: 0.4rem;
            text-align: center;
            position: absolute;
            bottom: -22px;
            left: 50%;
            transform: translateX(-50%);
            white-space: nowrap;
        }
        .step-label.completed { color: #10b981; }
        .step-label.active { color: #818cf8; }
        .step-label.upcoming { color: #475569; }
        .step-line {
            width: 48px; height: 2px;
            margin: 0 4px;
        }
        .step-line.completed { background: linear-gradient(90deg, #10b981, #10b981); }
        .step-line.upcoming { background: rgba(51, 65, 85, 0.4); }

        /* ─── ANIMATIONS ─── */
        @keyframes fadeInUp {
            from { opacity: 0; transform: translateY(16px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes slideInLeft {
            from { opacity: 0; transform: translateX(-20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        @keyframes scaleIn {
            from { opacity: 0; transform: scale(0.92); }
            to { opacity: 1; transform: scale(1); }
        }
        @keyframes pulseGlow {
            0%, 100% { box-shadow: 0 0 16px rgba(99, 102, 241, 0.3); }
            50% { box-shadow: 0 0 28px rgba(99, 102, 241, 0.5); }
        }
        @keyframes shimmer {
            0% { background-position: -200% 0; }
            100% { background-position: 200% 0; }
        }
        @keyframes gradientShift {
            0%, 100% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
        }

        /* ─── ANIMATION DELAYS ─── */
        .anim-delay-1 { animation: fadeInUp 0.6s ease-out 0.1s both; }
        .anim-delay-2 { animation: fadeInUp 0.6s ease-out 0.2s both; }
        .anim-delay-3 { animation: fadeInUp 0.6s ease-out 0.3s both; }
        .anim-delay-4 { animation: fadeInUp 0.6s ease-out 0.4s both; }

        /* ─── COMPANY GRID CARDS ─── */
        .company-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 1.5rem;
            margin-top: 2rem;
            animation: fadeInUp 0.8s ease-out 0.3s both;
        }
        .company-card {
            background: rgba(30, 41, 59, 0.4);
            border: 1px solid rgba(148, 163, 184, 0.1);
            border-radius: 16px;
            padding: 1.5rem 1rem;
            text-align: center;
            transition: all 0.3s ease;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 120px;
        }
        .company-card:hover {
            transform: translateY(-5px) scale(1.02);
            background: rgba(30, 41, 59, 0.7);
            border-color: rgba(16, 185, 129, 0.4);
            box-shadow: 0 10px 25px rgba(16, 185, 129, 0.15);
        }
        .company-card span {
            font-weight: 700;
            color: #f1f5f9;
            font-size: 1.1rem;
            letter-spacing: -0.01em;
        }

        /* ─── INTERVIEW ANIMATIONS ─── */
        .typing-indicator {
            display: flex;
            align-items: center;
            gap: 4px;
            padding: 1rem;
            background: rgba(30, 41, 59, 0.4);
            border-radius: 16px;
            width: fit-content;
            margin-bottom: 1.5rem;
            animation: fadeInUp 0.4s ease-out;
        }
        .typing-dot {
            width: 8px; height: 8px;
            background: #10b981;
            border-radius: 50%;
            animation: typing 1.4s infinite ease-in-out both;
        }
        .typing-dot:nth-child(1) { animation-delay: -0.32s; }
        .typing-dot:nth-child(2) { animation-delay: -0.16s; }
        @keyframes typing {
            0%, 80%, 100% { transform: scale(0); }
            40% { transform: scale(1); }
        }

        .voice-waveform {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 4px;
            height: 40px;
            margin: 1rem 0;
        }
        .waveform-bar {
            width: 6px;
            background: linear-gradient(180deg, #10b981, #6366f1);
            border-radius: 3px;
            animation: wave 1.2s infinite ease-in-out;
        }
        .waveform-bar:nth-child(1) { height: 10px; animation-delay: -1.2s; }
        .waveform-bar:nth-child(2) { height: 20px; animation-delay: -1.1s; }
        .waveform-bar:nth-child(3) { height: 35px; animation-delay: -1.0s; }
        .waveform-bar:nth-child(4) { height: 25px; animation-delay: -0.9s; }
        .waveform-bar:nth-child(5) { height: 15px; animation-delay: -0.8s; }
        @keyframes wave {
            0%, 100% { transform: scaleY(0.4); opacity: 0.5; }
            50% { transform: scaleY(1); opacity: 1; }
        }

        .score-popup {
            position: absolute;
            right: 20px;
            top: -10px;
            background: #10b981;
            color: #fff;
            padding: 4px 10px;
            border-radius: 20px;
            font-weight: 800;
            font-size: 0.9rem;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.4);
            animation: popIn 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) both, floatUp 2s ease-in-out infinite;
        }
        @keyframes popIn {
            0% { transform: scale(0) translateY(20px); opacity: 0; }
            100% { transform: scale(1) translateY(0); opacity: 1; }
        }
        @keyframes floatUp {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-5px); }
        }
        
        .slide-in-right {
            animation: slideInRight 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        @keyframes slideInRight {
            0% { transform: translateX(50px); opacity: 0; }
            100% { transform: translateX(0); opacity: 1; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_progress(current_step: str) -> None:
    steps = [
        ("home", "Home", "🏠"),
        ("upload", "Resume", "📄"),
        ("configure", "Setup", "⚙️"),
        ("interview", "Interview", "🎙️"),
        ("dashboard", "Results", "📊"),
    ]
    current_index = next((i for i, (key, _, _) in enumerate(steps) if key == current_step), 0)

    html_parts = ['<div class="step-progress">']
    for i, (key, label, icon) in enumerate(steps):
        if i < current_index:
            state = "completed"
            dot_content = "✓"
        elif i == current_index:
            state = "active"
            dot_content = icon
        else:
            state = "upcoming"
            dot_content = icon

        html_parts.append(
            f'<div class="step-item">'
            f'<div class="step-dot {state}">{dot_content}'
            f'<span class="step-label {state}">{label}</span>'
            f'</div>'
        )
        if i < len(steps) - 1:
            line_state = "completed" if i < current_index else "upcoming"
            html_parts.append(f'<div class="step-line {line_state}"></div>')
        html_parts.append('</div>')
    html_parts.append('</div>')
    st.markdown("".join(html_parts), unsafe_allow_html=True)
    st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)
