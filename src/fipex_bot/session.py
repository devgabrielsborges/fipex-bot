"""
fipex_bot.session
=================
Session management for the Fipex Telegram Bot.

Each Telegram chat gets its own ``SQLiteSession`` keyed by the chat ID
(``str(message.chat.id)``).  Sessions are backed by a SQLite database whose
path is read from the ``FIPEX_SESSION_DB_PATH`` environment variable
(default: ``sessions.db``).

Isolation guarantee: because every chat ID produces a distinct session key,
conversation histories from different users never mix.
"""

from __future__ import annotations

import os

from agents.memory.sqlite_session import SQLiteSession

# ---------------------------------------------------------------------------
# Default SQLite path from environment
# ---------------------------------------------------------------------------

_DEFAULT_SESSION_DB = "sessions.db"


def _get_db_path() -> str:
    """Return the SQLite database path from env or the default."""
    return os.environ.get("FIPEX_SESSION_DB_PATH", _DEFAULT_SESSION_DB)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_session(chat_id: str) -> SQLiteSession:
    """Return a ``SQLiteSession`` for the given Telegram *chat_id*.

    The session is backed by the SQLite file at ``FIPEX_SESSION_DB_PATH``.
    Each unique *chat_id* maps to a distinct session so that conversations
    from different users remain fully isolated.

    Parameters
    ----------
    chat_id:
        The Telegram ``message.chat.id`` cast to a string.

    Returns
    -------
    SQLiteSession
        A session object ready to be passed to ``Runner.run(..., session=...)``.
    """
    db_path = _get_db_path()
    return SQLiteSession(session_id=chat_id, db_path=db_path)
