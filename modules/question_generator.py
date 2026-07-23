"""Adaptive interview question generation."""

from __future__ import annotations

from typing import Any

from modules.nemotron_client import get_nemotron_client


def generate_interview_questions(
    resume_data: dict[str, Any],
    company: str,
    role: str,
    difficulty: str,
    count: int = 5,
    previous_answers: list[dict[str, Any]] | None = None,
    weak_areas: list[str] | None = None,
) -> list[str]:
    """Generate interview questions using Nemotron via OpenRouter."""
    client = get_nemotron_client()
    print("STEP 1: Got Nemotron client")
    if not client.is_configured:
        raise RuntimeError(client.configuration_error)
    print("STEP 2: Calling generate_questions()")
    questions = client.generate_questions(
        resume_data=resume_data,
        company=company,
        role=role,
        difficulty=difficulty,
        count=count,
        previous_answers=previous_answers,
        weak_areas=weak_areas,
    )
    if not questions:
        raise RuntimeError("Model did not return any interview questions.")
    return questions[:count]


def generate_follow_up_question(
    question: str,
    answer: str,
    evaluation: dict[str, Any],
    role: str,
) -> str:
    """Generate an adaptive follow-up question."""
    client = get_nemotron_client()
    if not client.is_configured:
        raise RuntimeError(client.configuration_error)

    follow_up = client.generate_followup(
        question=question,
        answer=answer,
        evaluation=evaluation,
        role=role,
    )
    if not follow_up:
        raise RuntimeError("Model did not return a follow-up question.")
    return follow_up
