"""Base AI agent class with optional LLM API reasoning and deterministic rule-based fallback."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

import httpx

from ..config import GEMINI_API_KEY, OPENAI_API_KEY
from ..database import utc_now_iso


class BaseAgent:
    """Shared lifecycle, logging, and optional LLM integration for specialized agents."""

    name: str = "Base Agent"
    role_title: str = "AI Specialist"

    def update_state(
        self,
        conn: sqlite3.Connection,
        status: str,
        current_task: str,
        metrics: dict[str, Any] | None = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO agent_states (agent_name, role_title, status, current_task, last_run_at, metrics_json)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(agent_name) DO UPDATE SET
                status = excluded.status,
                current_task = excluded.current_task,
                last_run_at = excluded.last_run_at,
                metrics_json = excluded.metrics_json
            """,
            (
                self.name,
                self.role_title,
                status,
                current_task,
                utc_now_iso(),
                json.dumps(metrics or {}),
            ),
        )

    def log(
        self,
        conn: sqlite3.Connection,
        message: str,
        level: str = "INFO",
        emergency_id: int | None = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO agent_logs (agent_name, level, message, emergency_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (self.name, level, message, emergency_id, utc_now_iso()),
        )

    def generate_ai_summary(self, prompt: str, fallback_text: str) -> tuple[str, str]:
        """
        Try configured LLM API (Gemini or OpenAI) for enhanced natural-language insight;
        always fall back gracefully to deterministic rule-based reasoning.
        """
        if GEMINI_API_KEY:
            try:
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
                )
                body = {"contents": [{"parts": [{"text": prompt}]}]}
                with httpx.Client(timeout=5.0) as client:
                    resp = client.post(url, json=body)
                    resp.raise_for_status()
                    data = resp.json()
                text = (
                    data["candidates"][0]["content"]["parts"][0]["text"].strip()
                )
                if text:
                    return text, "LLM (Gemini API)"
            except Exception:
                pass

        if OPENAI_API_KEY:
            try:
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {OPENAI_API_KEY}"}
                body = {
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 180,
                }
                with httpx.Client(timeout=5.0) as client:
                    resp = client.post(url, headers=headers, json=body)
                    resp.raise_for_status()
                    data = resp.json()
                text = data["choices"][0]["message"]["content"].strip()
                if text:
                    return text, "LLM (OpenAI API)"
            except Exception:
                pass

        return fallback_text, "Rule-Based AI Engine"
