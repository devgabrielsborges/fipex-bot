"""
tests/unit/test_session.py
==========================
Unit tests for session management (fipex_bot.session).

No live database or LLM required — all SQLite I/O uses a temp directory.

Run with:
    pytest tests/unit/test_session.py -v
"""

from __future__ import annotations

import os


class TestGetSession:
    """Unit tests for get_session()."""

    def test_session_id_matches_chat_id(self, tmp_path, monkeypatch):
        monkeypatch.setenv("FIPEX_SESSION_DB_PATH", str(tmp_path / "test.db"))
        from fipex_bot.session import get_session

        session = get_session("chat_123")
        assert session.session_id == "chat_123"

    def test_different_chat_ids_yield_different_sessions(self, tmp_path, monkeypatch):
        monkeypatch.setenv("FIPEX_SESSION_DB_PATH", str(tmp_path / "test.db"))
        from fipex_bot.session import get_session

        s1 = get_session("chat_aaa")
        s2 = get_session("chat_bbb")
        assert s1.session_id != s2.session_id

    def test_same_chat_id_gives_same_session_key(self, tmp_path, monkeypatch):
        monkeypatch.setenv("FIPEX_SESSION_DB_PATH", str(tmp_path / "test.db"))
        from fipex_bot.session import get_session

        s1 = get_session("chat_xyz")
        s2 = get_session("chat_xyz")
        assert s1.session_id == s2.session_id

    def test_default_db_path_from_env(self, tmp_path, monkeypatch):
        custom_path = str(tmp_path / "custom.db")
        monkeypatch.setenv("FIPEX_SESSION_DB_PATH", custom_path)

        # Force reload so the env var is picked up.
        import importlib

        from fipex_bot import session as session_module

        importlib.reload(session_module)

        s = session_module.get_session("abc")
        assert s.session_id == "abc"

    def test_no_env_var_uses_default_path(self, monkeypatch):
        monkeypatch.delenv("FIPEX_SESSION_DB_PATH", raising=False)
        from fipex_bot.session import _get_db_path

        path = _get_db_path()
        assert path == "sessions.db"
