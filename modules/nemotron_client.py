"""OpenRouter Nemotron API wrapper."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

from modules.utils import extract_json_from_text

load_dotenv()

_EXTRA_HEADERS = {
    "HTTP-Referer": "http://localhost:8501",
    "X-Title": "HireSense AI",
}


class NemotronClient:
    """Reusable client for OpenRouter chat completions."""

    def __init__(self) -> None:
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.base_url = os.getenv(
            "OPENROUTER_BASE_URL",
            "https://openrouter.ai/api/v1",
        ).strip()
        self.model = os.getenv(
            "MODEL_NAME",
            "nvidia/nemotron-3-ultra-550b-a55b:free",
        ).strip()
        self._client: OpenAI | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

    @property
    def configuration_error(self) -> str:
        missing = []
        if not self.api_key:
            missing.append("OPENROUTER_API_KEY")
        if not self.base_url:
            missing.append("OPENROUTER_BASE_URL")
        if not self.model:
            missing.append("MODEL_NAME")
        if missing:
            return f"Missing environment variables: {', '.join(missing)}"
        return ""

    def _get_client(self) -> OpenAI:
        if not self.is_configured:
            raise RuntimeError(self.configuration_error or "Nemotron is not configured.")
        if self._client is None:
            self._client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._client

    def _chat(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
        max_tokens: int = 2048,
    ) -> str:
        client = self._get_client()
        print("STEP 3: Sending request to OpenRouter...")
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=30,
            extra_headers=_EXTRA_HEADERS,
        )
        print("STEP 4: Response received from OpenRouter")
        content = response.choices[0].message.content or ""
        # print("RAW RESPONSE:")
        # print(content)
        
        
        return content.strip()

    def parse_resume(self, raw_text: str) -> dict[str, Any]:
        """Parse raw resume text into semantic sections."""
        system_prompt = (
            "You are an expert HR recruitment parser. Your job is to extract semantic sections "
            "from a raw resume text and return it strictly as valid JSON.\n"
            "Do NOT fabricate information. If a section does not exist, return an empty list or string as appropriate.\n"
            "Follow these classification rules strictly:\n"
            "- Education: Only Degree, College, University, CGPA, Graduation Year. Never include Career Objective, Technical Skills, or Summary text.\n"
            "- Experience: ONLY internships, jobs, freelancing, assistantships, or employment. If none, return ['No professional experience found.']. Do not include academic projects.\n"
            "- Projects: Only actual projects (e.g., 'Portfolio Website', 'Ad Performance Predictor').\n"
            "- Skills: Extract only programming languages, frameworks, libraries, databases, cloud, and AI tools.\n"
            "- Career Objective: Extract the objective statement separately. Never place it in Education.\n"
            "- Achievements: Hackathons, Awards, Certifications, Research, Publications."
        )
        user_prompt = f"""
Extract the following resume text into semantic sections. KEEP ALL DESCRIPTIONS VERY CONCISE (1-2 sentences max) to prevent truncation.

Raw Text:
{raw_text}

Return JSON EXACTLY in this format:
{{
  "name": "Candidate Name",
  "career_objective": "Concise objective...",
  "education": ["Degree - College - CGPA"],
  "experience": ["Role at Company (Duration) - Concise summary of what they did"],
  "projects": ["Project Name - Concise description"],
  "skills": ["Python", "React", "AWS"],
  "achievements": ["Hackathon Winner"]
}}
"""
        raw = self._chat(system_prompt, user_prompt, temperature=0.1, max_tokens=3000)
        parsed = extract_json_from_text(raw)
        if parsed:
            return parsed
        
        # Fallback if parsing completely fails
        return {
            "name": "Candidate",
            "career_objective": "",
            "education": [],
            "experience": ["No professional experience found."],
            "projects": [],
            "skills": [],
            "achievements": [],
        }

    def generate_questions(
        self,
        resume_data: dict[str, Any],
        company: str,
        role: str,
        difficulty: str,
        count: int = 5,
        previous_answers: list[dict[str, Any]] | None = None,
        weak_areas: list[str] | None = None,
    ) -> list[str]:
        system_prompt = (
            "You are a friendly, conversational Talent Acquisition Specialist and HR Interviewer from a top IT company (like Hexaware, Mu Sigma, Nokia, Infosys, TCS, Cognizant). "
            "Your goal is to evaluate whether the candidate understands their own project, not whether they memorized textbook definitions. "
            "DO NOT ask generic 'exam-like' questions. "
            "Questions must sound exactly like a real human HR talking naturally and friendly. "
            "Keep questions very brief (max 2-3 lines). "
            "Return ONLY valid JSON with a 'questions' key containing a list of strings."
        )
        
        # Determine Fresher vs Experienced
        experience_list = resume_data.get("experience", [])
        is_fresher = len(experience_list) == 0 or (len(experience_list) == 1 and "intern" in str(experience_list[0]).lower())
        exp_level = "Fresher (Entry Level)" if is_fresher else "Experienced"
        
        context_block = ""
        if previous_answers:
            context_block += f"\nPrevious Q&A:\n{json.dumps(previous_answers, indent=2)}\n"
        if weak_areas:
            context_block += f"\nCandidate weak areas to probe:\n{json.dumps(weak_areas)}\n"

        user_prompt = f"""
Create {count} adaptive interview questions for this candidate.

Company: {company}
Role: {role}
Difficulty: {difficulty}
Experience Level: {exp_level}

Candidate profile:
{json.dumps(resume_data, indent=2)}
{context_block}

RULES:
1. If {exp_level} == 'Fresher (Entry Level)':
   - Gradually increase difficulty.
   - Follow this EXACT flow (scale according to {count} questions): 1. Resume introduction, 2. Project overview, 3. Technologies used, 4. Why those technologies were selected, 5. Challenges faced, 6. Fundamentals, 7. Small scenario-based question, 8. Behavioural question.
   - NEVER ask senior software engineering, architecture, or system design questions.
   - NEVER assume production-scale experience.
2. If {exp_level} == 'Experienced': increase depth and ask about architecture, scaling, production issues, and technical leadership.
3. Project questions must ONLY use technologies present in that specific project. (e.g., If a project used Python, Whisper, Edge TTS, and Streamlit, ask ONLY about those. Do NOT ask about React, Kubernetes, Docker, AWS, System Design, etc., unless present).
4. Questions must sound natural, friendly, conversational, and exactly like a human HR interviewer. Use simple language.
5. Include at least one natural behavioral question (e.g., handling conflicts, missing deadlines).
6. MAXIMUM question length: 2-3 lines. Keep it very conversational.

Return JSON EXACTLY like this:
{{"questions": ["question 1", "question 2", "..."]}}
"""
        raw = self._chat(system_prompt, user_prompt, temperature=0.5)
        parsed = extract_json_from_text(raw)

        questions = parsed.get("questions", [])



        if isinstance(questions, list) and questions:
            return [str(q).strip() for q in questions if str(q).strip()]
        return [line.strip("- ").strip() for line in raw.splitlines() if line.strip()][:count]

    def evaluate_answer(
        self,
        question: str,
        answer: str,
        resume_data: dict[str, Any],
        role: str,
    ) -> dict[str, Any]:
        system_prompt = (
            "You are a Senior Technical Evaluator and HR Professional. "
            "Return ONLY valid JSON with numeric scores 0-100 and detailed string feedback."
        )
        user_prompt = f"""
Evaluate this interview answer FAIRLY and contextually.

Role: {role}
Question: {question}
Answer: {answer}

Candidate profile:
{json.dumps(resume_data, indent=2)}

RULES FOR EVALUATION:
1. Do NOT penalize the candidate if their wording differs from an internet textbook definition.
2. Judge heavily on: Concept understanding, Logic, Practical thinking, Confidence, Communication, and Ownership.
3. If the answer is technically correct or practically sound, give a high score.
4. If the candidate says "I don't remember exactly but..." or shows genuine problem-solving, DO NOT heavily penalize. Reward honesty.
5. Generate hidden "hr_notes" based on their response style (e.g., "Candidate memorized answer", "Showed strong ownership", "Needed hints").

Return JSON EXACTLY like this:
{{
  "overall": 0,
  "understanding": 0,
  "logic": 0,
  "ownership": 0,
  "communication": 0,
  "confidence": 0,
  "problem_solving": 0,
  "strengths": ["..."],
  "weak_areas": ["..."],
  "why_score": "Brief reason for the score",
  "ideal_answer": "What the perfect answer looks like",
  "interviewer_interpretation": "How a human HR interpreted this answer",
  "how_to_improve": "Actionable advice",
  "hr_notes": "Internal recruiter notes (e.g., 'Candidate seemed nervous but recovered')",
  "feedback": "Friendly feedback shown to candidate"
}}
"""
        raw = self._chat(system_prompt, user_prompt, temperature=0.3)
        parsed = extract_json_from_text(raw)
        if not parsed:
            parsed = {
                "overall": 60,
                "understanding": 60,
                "logic": 60,
                "ownership": 60,
                "communication": 60,
                "confidence": 60,
                "problem_solving": 60,
                "strengths": ["Provided a response"],
                "weak_areas": ["Could add more detail"],
                "why_score": "Fallback score applied",
                "ideal_answer": "A clear, detailed response to the question.",
                "interviewer_interpretation": "Candidate gave a generic or unparseable response.",
                "how_to_improve": "Provide more specific details.",
                "hr_notes": "Parsing failed, generic fallback used.",
                "feedback": raw[:500] if raw else "Evaluation completed.",
            }
        return parsed

    def generate_followup(
        self,
        question: str,
        answer: str,
        evaluation: dict[str, Any],
        role: str,
    ) -> str:
        system_prompt = (
            "You are an adaptive interviewer. "
            "Return ONLY valid JSON with key 'follow_up' containing one follow-up question."
        )
        user_prompt = f"""
Based on the candidate's answer, generate ONE targeted follow-up question.

Role: {role}
Original question: {question}
Answer: {answer}
Evaluation summary: {json.dumps(evaluation, indent=2)}

The follow-up should probe weak areas or clarify technical depth.
Return JSON: {{"follow_up": "your question"}}
"""
        raw = self._chat(system_prompt, user_prompt, temperature=0.5, max_tokens=512)
        parsed = extract_json_from_text(raw)
        follow_up = parsed.get("follow_up", "")
        if follow_up:
            return str(follow_up).strip()
        return raw.strip().splitlines()[0] if raw.strip() else ""

    def learning_roadmap(
        self,
        resume_data: dict[str, Any],
        role: str,
        weak_areas: list[str],
        evaluations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        system_prompt = (
            "You are a career coach. "
            "Return ONLY valid JSON with a personalized learning roadmap."
        )
        user_prompt = f"""
Create a learning roadmap for this candidate.

Target role: {role}
Resume: {json.dumps(resume_data, indent=2)}
Weak areas: {json.dumps(weak_areas)}
Evaluation history: {json.dumps(evaluations, indent=2)}

Return JSON:
{{
  "summary": "short overview",
  "milestones": [
    {{"title": "...", "description": "...", "resources": ["..."], "timeline_weeks": 2}}
  ],
  "priority_skills": ["..."],
  "weekly_roadmap": [
    {{"week": 1, "focus": "...", "tasks": ["..."]}}
  ],
  "resources": ["..."],
  "practice_plan": ["daily/weekly actions"]
}}
"""
        raw = self._chat(system_prompt, user_prompt, temperature=0.4, max_tokens=2048)
        parsed = extract_json_from_text(raw)
        if parsed:
            return parsed
        return {
            "summary": raw[:300] if raw else "Focus on strengthening weak areas.",
            "milestones": [],
            "priority_skills": weak_areas[:5],
            "weekly_roadmap": [],
            "resources": [],
            "practice_plan": ["Review fundamentals", "Practice mock interviews"],
        }

    def summary(
        self,
        resume_data: dict[str, Any],
        role: str,
        company: str,
        evaluations: list[dict[str, Any]],
        monitoring_metrics: dict[str, Any] = None,
        timeline: list[str] = None,
    ) -> dict[str, Any]:
        system_prompt = (
            "You are an interview panel lead and senior HR evaluator. "
            "Return ONLY valid JSON summarizing the full interview, including behavioral analysis."
        )
        
        # Removed monitoring formatting

        user_prompt = f"""
Summarize this interview session holistically. Include technical performance AND behavioral monitoring.

Company: {company}
Role: {role}
Candidate Resume: {json.dumps(resume_data, indent=2)}
Evaluations: {json.dumps(evaluations, indent=2)}

RULES:
1. Provide a holistic "hiring_recommendation" from ONE of these exactly: "Strong Hire", "Hire", "Borderline Hire", "Needs Improvement", "Do Not Recommend Yet".
2. Generate "hr_observations" that read like natural notes from a real HR interviewer. Combine both answer quality AND behavioral signals from the evaluations.
3. Recommend "next_steps" for the candidate based on performance.

Return JSON EXACTLY in this format:
{{
  "executive_summary": "...",
  "hiring_recommendation": "...",
  "hiring_justification": "...",
  "top_strengths": ["..."],
  "critical_gaps": ["..."],
  "hr_observations": "...",
  "next_steps": ["..."]
}}
"""
        raw = self._chat(system_prompt, user_prompt, temperature=0.4, max_tokens=2000)
        parsed = extract_json_from_text(raw)
        if parsed:
            return parsed
        return {
            "executive_summary": raw[:500] if raw else "Interview completed.",
            "hiring_recommendation": "Needs Improvement",
            "hiring_justification": "Fallback evaluation.",
            "top_strengths": [],
            "critical_gaps": [],
            "hr_observations": "Could not generate full observations.",
            "next_steps": [],
        }


import streamlit as st

@st.cache_resource
def get_nemotron_client() -> NemotronClient:
    return NemotronClient()
