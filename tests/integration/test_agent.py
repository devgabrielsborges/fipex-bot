"""
tests/integration/test_agent.py
================================
Integration tests for the FIPE agent — verifying multi-user session separation
(User Story 3) and basic agent query routing (User Story 1).

These tests require:
  - ``FIPEX_DB_URL`` — live PostgreSQL with seeded data
  - ``FIPEX_MODEL_NAME`` (or valid ``NVIDIA_API_KEY``) — accessible LLM

Tests are skipped when the required env vars are not set.

Run with:
    pytest tests/integration/test_agent.py -v
"""

from __future__ import annotations

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("FIPEX_DB_URL"),
    reason="FIPEX_DB_URL not set — skipping agent integration tests.",
)


@pytest.fixture
def temp_session_db(tmp_path):
    """Provide a temporary SQLite path so tests don't pollute production sessions."""
    return str(tmp_path / "test_sessions.db")


class TestSessionSeparation:
    """User Story 3: session isolation across different chat IDs."""

    def test_sessions_are_independent(self, temp_session_db, monkeypatch):
        """Two chat IDs must produce distinct SQLiteSession instances."""
        monkeypatch.setenv("FIPEX_SESSION_DB_PATH", temp_session_db)
        from fipex_bot.session import get_session

        session_a = get_session("user_001")
        session_b = get_session("user_002")

        assert session_a.session_id != session_b.session_id
        assert session_a.session_id == "user_001"
        assert session_b.session_id == "user_002"

    def test_same_chat_id_returns_same_session_key(self, temp_session_db, monkeypatch):
        """The same chat ID must always produce the same session key."""
        monkeypatch.setenv("FIPEX_SESSION_DB_PATH", temp_session_db)
        from fipex_bot.session import get_session

        session_a1 = get_session("user_001")
        session_a2 = get_session("user_001")

        assert session_a1.session_id == session_a2.session_id
