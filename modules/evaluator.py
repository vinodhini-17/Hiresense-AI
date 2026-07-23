"""Answer evaluation using Nemotron via OpenRouter."""

from __future__ import annotations

from typing import Any

from modules.nemotron_client import get_nemotron_client
from modules.utils import clamp_score


def evaluate_answer(
    question: str,
    answer: str,
    resume_data: dict[str, Any],
    role: str,
) -> dict[str, Any]:
    """Evaluate an interview answer and normalize score fields."""
    client = get_nemotron_client()
    if not client.is_configured:
        raise RuntimeError(client.configuration_error)

    if not answer.strip():
        return {
            "overall": 0.0,
            "understanding": 0.0,
            "logic": 0.0,
            "ownership": 0.0,
            "communication": 0.0,
            "confidence": 0.0,
            "problem_solving": 0.0,
            "strengths": [],
            "weak_areas": ["No answer provided"],
            "why_score": "Candidate provided no answer.",
            "ideal_answer": "Any relevant response.",
            "interviewer_interpretation": "Candidate was silent or skipped.",
            "how_to_improve": "Always attempt an answer.",
            "hr_notes": "Skipped question.",
            "feedback": "Please provide an answer before evaluation.",
        }

    raw = client.evaluate_answer(
        question=question,
        answer=answer,
        resume_data=resume_data,
        role=role,
    )

    return {
        "overall": clamp_score(raw.get("overall", 0)),
        "understanding": clamp_score(raw.get("understanding", 0)),
        "logic": clamp_score(raw.get("logic", 0)),
        "ownership": clamp_score(raw.get("ownership", 0)),
        "communication": clamp_score(raw.get("communication", 0)),
        "confidence": clamp_score(raw.get("confidence", 0)),
        "problem_solving": clamp_score(raw.get("problem_solving", 0)),
        "strengths": [str(s) for s in raw.get("strengths", []) if s],
        "weak_areas": [str(w) for w in raw.get("weak_areas", []) if w],
        "why_score": str(raw.get("why_score", "")).strip(),
        "ideal_answer": str(raw.get("ideal_answer", "")).strip(),
        "interviewer_interpretation": str(raw.get("interviewer_interpretation", "")).strip(),
        "how_to_improve": str(raw.get("how_to_improve", "")).strip(),
        "hr_notes": str(raw.get("hr_notes", "")).strip(),
        "feedback": str(raw.get("feedback", "")).strip(),
    }


def build_interview_summary(
    resume_data: dict[str, Any],
    role: str,
    company: str,
    evaluations: list[dict[str, Any]],
    monitoring_metrics: dict[str, Any] = None,
    timeline: list[str] = None,
) -> dict[str, Any]:
    """Generate final interview summary."""
    client = get_nemotron_client()
    if not client.is_configured:
        raise RuntimeError(client.configuration_error)
    return client.summary(
        resume_data=resume_data,
        role=role,
        company=company,
        evaluations=evaluations,
        monitoring_metrics=monitoring_metrics,
        timeline=timeline,
    )


def build_learning_roadmap(
    resume_data: dict[str, Any],
    role: str,
    weak_areas: list[str],
    evaluations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Generate personalized learning roadmap."""
    client = get_nemotron_client()
    if not client.is_configured:
        raise RuntimeError(client.configuration_error)
    return client.learning_roadmap(
        resume_data=resume_data,
        role=role,
        weak_areas=weak_areas,
        evaluations=evaluations,
    )
