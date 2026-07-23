"""Supabase client for HireSense AI persistence."""

from __future__ import annotations

import os
import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import threading

from dotenv import load_dotenv

load_dotenv()

try:
    from supabase import Client, create_client
except ImportError:  # pragma: no cover
    Client = Any  # type: ignore
    create_client = None  # type: ignore

LOCAL_DB_PATH = Path("local_sync.db")
_local_db_lock = threading.Lock()

def _init_local_db():
    with _local_db_lock:
        with sqlite3.connect(LOCAL_DB_PATH) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS local_questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    question_text TEXT,
                    question_order INTEGER,
                    is_follow_up BOOLEAN,
                    synced BOOLEAN DEFAULT 0
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS local_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id TEXT,
                    answer_text TEXT,
                    transcript TEXT,
                    input_mode TEXT,
                    synced BOOLEAN DEFAULT 0
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS local_scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    answer_id TEXT,
                    scores_json TEXT,
                    synced BOOLEAN DEFAULT 0
                )
            ''')

_init_local_db()

SCHEMA_TABLES = (
    "users",
    "resumes",
    "interview_sessions",
    "questions",
    "answers",
    "scores",
    "reports",
)


class SupabaseService:
    """Reusable Supabase wrapper for auth and data persistence."""

    def __init__(self) -> None:
        self.url = os.getenv("SUPABASE_URL", "").strip()
        self.anon_key = os.getenv("SUPABASE_KEY", "").strip()
        self.service_key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
        self._client: Client | None = None
        self._schema_checked = False
        self._schema_ok = False

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.anon_key and create_client is not None)

    @property
    def configuration_error(self) -> str:
        if create_client is None:
            return "Supabase package is not installed."
        missing = []
        if not self.url:
            missing.append("SUPABASE_URL")
        if not self.anon_key:
            missing.append("SUPABASE_KEY")
        if missing:
            return f"Missing environment variables: {', '.join(missing)}"
        return ""

    def get_client(self) -> Client:
        if not self.is_configured:
            raise RuntimeError(self.configuration_error or "Supabase is not configured.")
        if self._client is None:
            key = self.service_key or self.anon_key
            self._client = create_client(self.url, key)
        return self._client

    def ensure_schema(self) -> tuple[bool, str]:
        """Verify required tables exist; return status and message. Never fail hard."""
        if self._schema_checked:
            if self._schema_ok:
                return True, ""
            return False, "Database tables are missing or Supabase is unreachable. Falling back to local storage."

        self._schema_checked = True
        if not self.is_configured:
            return False, self.configuration_error

        missing: list[str] = []
        try:
            client = self.get_client()
            for table in SCHEMA_TABLES:
                try:
                    client.table(table).select("id").limit(1).execute()
                except Exception as exc:
                    message = str(exc).lower()
                    if ("does not exist" in message or "42p01" in message
                            or "relation" in message or "could not find" in message
                            or "pgrst205" in message):
                        missing.append(table)
                    else:
                        print(f"[Supabase] Warning: Could not verify table '{table}': {exc}")
                        # Don't fail entirely on connection/timeout errors, just assume tables exist or use fallback
        except Exception as exc:
            self._schema_ok = False
            return False, f"Supabase connection failed: {exc}. Using local fallback."

        if missing:
            self._schema_ok = False
            return False, f"Missing tables: {', '.join(missing)}. Run schema SQL. Using local fallback."
        self._schema_ok = True
        return True, ""

    def upsert_user(self, email: str, full_name: str = "") -> dict[str, Any] | None:
        try:
            client = self.get_client()
            payload = {"email": email, "full_name": full_name}
            result = client.table("users").upsert(payload, on_conflict="email").execute()
            rows = result.data or []
            return rows[0] if rows else None
        except Exception as e:
            print(f"[Supabase Fallback] Error upserting user: {e}")
            return {"id": f"local_u_{datetime.now(timezone.utc).timestamp()}", "email": email}

    def save_resume(
        self,
        user_id: str | None,
        file_path: str,
        parsed_data: dict[str, Any],
    ) -> dict[str, Any] | None:
        try:
            client = self.get_client()
            payload = {
                "user_id": user_id if user_id and not str(user_id).startswith("local_") else None,
                "file_path": file_path,
                "name": parsed_data.get("name", ""),
                "skills": parsed_data.get("skills", []),
                "technologies": parsed_data.get("technologies", []),
                "education": parsed_data.get("education", []),
                "projects": parsed_data.get("projects", []),
                "experience": parsed_data.get("experience", []),
                "raw_text": parsed_data.get("raw_text", ""),
            }
            result = client.table("resumes").insert(payload).execute()
            rows = result.data or []
            return rows[0] if rows else None
        except Exception as e:
            print(f"[Supabase Fallback] Error saving resume: {e}")
            return {"id": f"local_r_{datetime.now(timezone.utc).timestamp()}"}

    def create_interview_session(
        self,
        user_id: str | None,
        resume_id: str | None,
        company: str,
        role: str,
        difficulty: str,
        interview_mode: str,
        question_count: int = 5,
    ) -> dict[str, Any] | None:
        try:
            client = self.get_client()
            payload = {
                "user_id": user_id if user_id and not str(user_id).startswith("local_") else None,
                "resume_id": resume_id if resume_id and not str(resume_id).startswith("local_") else None,
                "company": company,
                "role": role,
                "difficulty": difficulty,
                "interview_mode": interview_mode,
                "question_count": question_count,
                "status": "in_progress",
            }
            result = client.table("interview_sessions").insert(payload).execute()
            rows = result.data or []
            return rows[0] if rows else None
        except Exception as e:
            print(f"[Supabase Fallback] Error creating session: {e}")
            return {"id": f"local_session_{datetime.now(timezone.utc).timestamp()}"}

    def save_question(
        self,
        session_id: str,
        question_text: str,
        question_order: int,
        is_follow_up: bool = False,
    ) -> dict[str, Any] | None:
        try:
            client = self.get_client()
            payload = {
                "session_id": session_id,
                "question_text": question_text,
                "question_order": question_order,
                "is_follow_up": is_follow_up,
            }
            result = client.table("questions").insert(payload).execute()
            rows = result.data or []
            if rows: return rows[0]
        except Exception as e:
            print(f"[Supabase Fallback] Error saving question: {e}")

        # Local fallback
        local_id = f"local_q_{datetime.now(timezone.utc).timestamp()}"
        with _local_db_lock:
            with sqlite3.connect(LOCAL_DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO local_questions (session_id, question_text, question_order, is_follow_up) VALUES (?, ?, ?, ?)",
                    (session_id, question_text, question_order, is_follow_up)
                )
        return {"id": local_id, "session_id": session_id, "question_text": question_text}

    def save_answer(
        self,
        question_id: str,
        answer_text: str,
        transcript: str = "",
        input_mode: str = "text",
    ) -> dict[str, Any] | None:
        try:
            if not str(question_id).startswith("local_"):
                client = self.get_client()
                payload = {
                    "question_id": question_id,
                    "answer_text": answer_text,
                    "transcript": transcript,
                    "input_mode": input_mode,
                }
                result = client.table("answers").insert(payload).execute()
                rows = result.data or []
                if rows: return rows[0]
        except Exception as e:
            print(f"[Supabase Fallback] Error saving answer: {e}")

        # Local fallback
        local_id = f"local_a_{datetime.now(timezone.utc).timestamp()}"
        with _local_db_lock:
            with sqlite3.connect(LOCAL_DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO local_answers (question_id, answer_text, transcript, input_mode) VALUES (?, ?, ?, ?)",
                    (question_id, answer_text, transcript, input_mode)
                )
        return {"id": local_id, "question_id": question_id, "answer_text": answer_text}

    def save_score(
        self,
        answer_id: str,
        scores: dict[str, Any],
    ) -> dict[str, Any] | None:
        try:
            if not str(answer_id).startswith("local_"):
                client = self.get_client()
                payload = {
                    "answer_id": answer_id,
                    "overall": scores.get("overall", 0),
                    "communication": scores.get("communication", 0),
                    "grammar": scores.get("grammar", 0),
                    "technical": scores.get("technical", 0),
                    "keyword_match": scores.get("keyword_match", 0),
                    "confidence": scores.get("confidence", 0),
                    "completeness": scores.get("completeness", 0),
                    "strengths": scores.get("strengths", []),
                    "weak_areas": scores.get("weak_areas", []),
                    "feedback": scores.get("feedback", ""),
                }
                result = client.table("scores").insert(payload).execute()
                rows = result.data or []
                if rows: return rows[0]
        except Exception as e:
            print(f"[Supabase Fallback] Error saving score: {e}")
        
        # Local fallback
        local_id = f"local_s_{datetime.now(timezone.utc).timestamp()}"
        with _local_db_lock:
            with sqlite3.connect(LOCAL_DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO local_scores (answer_id, scores_json) VALUES (?, ?)",
                    (answer_id, json.dumps(scores))
                )
        return {"id": local_id, "answer_id": answer_id}

    def save_report(
        self,
        session_id: str,
        report_path: str,
        summary_data: dict[str, Any],
        roadmap_data: dict[str, Any],
    ) -> dict[str, Any] | None:
        client = self.get_client()
        payload = {
            "session_id": session_id,
            "report_path": report_path,
            "summary_data": summary_data,
            "roadmap_data": roadmap_data,
        }
        result = client.table("reports").insert(payload).execute()
        rows = result.data or []
        return rows[0] if rows else None

    def complete_session(self, session_id: str) -> None:
        client = self.get_client()
        client.table("interview_sessions").update({"status": "completed"}).eq(
            "id", session_id
        ).execute()

    def get_interview_history(self, limit: int = 20) -> list[dict[str, Any]]:
        """Fetch recent completed interview sessions."""
        client = self.get_client()
        result = (
            client.table("interview_sessions")
            .select("id, company, role, difficulty, interview_mode, status, created_at, question_count")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data or []


import streamlit as st

@st.cache_resource
def get_supabase_service() -> SupabaseService:
    return SupabaseService()
