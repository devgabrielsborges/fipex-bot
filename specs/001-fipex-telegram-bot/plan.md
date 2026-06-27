# Implementation Plan: Fipex Telegram Bot

**Branch**: `001-fipex-telegram-bot` | **Date**: 2026-06-27 | **Spec**: [spec.md](file:///home/bg/dev/fipex-bot/specs/001-fipex-telegram-bot/spec.md)

**Input**: Feature specification from `/specs/001-fipex-telegram-bot/spec.md`

## Summary

The goal of this feature is to implement a Telegram bot using `python-telegram-bot` that answers user queries about vehicle FIPE values. The core conversational engine will be an agent powered by the `openai-agents` package integrated with `litellm`. The system utilizes a PostgreSQL database containing over 19 million vehicle pricing records, exposes a read-only (GET) database search tool to the agent, maintains persistent conversation history using SQLite-backed sessions, and uses MLflow for tracing and observability.

## Technical Context

**Language/Version**: Python >=3.13

**Primary Dependencies**: `python-telegram-bot`, `openai-agents`, `litellm`, `mlflow`, `sqlalchemy`, `datasets`

**Storage**: PostgreSQL (FIPE tables), SQLite (User session logs)

**Testing**: `pytest`

**Target Platform**: Linux Server (running via Docker / `docker-compose`)

**Project Type**: web-service / telegram-bot

**Performance Goals**: Sub-3 second conversational responses; database load and index under 60 seconds.

**Constraints**: Database queries must be read-only (GET) from the bot agent. Observability must trace all conversation turns, model calls, and DB fetches via MLflow.

**Scale/Scope**: ~19,053,748 vehicle records.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **Library-First**: Core database logic, seeding routines, and agent wrappers are built as modular python scripts before wrapping them in Telegram handlers.
- [x] **CLI Interface**: Seeding, starting the bot, and basic utilities are exposed via a python CLI (`fipex-bot`).
- [x] **Test-First**: Target core components (config, DB retrieval, session management) are verified with unit and integration tests.
- [x] **Integration Testing**: Verify containerized PostgreSQL population and MLflow tracing works end-to-end.
- [x] **Observability / Simplicity**: High-value spans (agent turns, tool calls, DB lookups) are decorated with MLflow tracing. The design uses standard components to avoid unnecessary complexity.

## Project Structure

### Documentation (this feature)

```text
specs/001-fipex-telegram-bot/
├── plan.md              # This file
├── research.md          # Database bulk COPY & SQLiteSession analysis
├── data-model.md        # DB schemas (PostgreSQL & SQLite)
├── quickstart.md        # Run and validation guide
├── contracts/
│   ├── db_tool.json     # DB query tool schema
│   └── bot_interface.md # Telegram bot update patterns
└── tasks.md             # Task breakdown (created in tasks phase)
```

### Source Code (repository root)

```text
src/
├── fipex_bot/
│   ├── __init__.py
│   ├── cli.py           # CLI entrypoint for DB seed/populate and starting the bot
│   ├── agent.py         # OpenAI-Agents agent definition and database tool
│   ├── db.py            # PostgreSQL SQLAlchemy database interface and bulk importer
│   ├── session.py       # Session management logic using SQLiteSession
│   └── config/
│       ├── __init__.py  # Configuration resolver
│       └── models.yaml  # Model and LLM params configuration

tests/
├── integration/
│   ├── test_agent.py    # Integration test for agent queries and tool calling
│   └── test_db.py       # Integration test for DB seed and lookups
└── unit/
    ├── test_config.py   # Unit test for config loading
    └── test_session.py  # Unit test for session storage
```

**Structure Decision**: A single-project layout is selected. All bot, database helper, and agent files are modularized under `src/fipex_bot`, with tests organized in `tests/unit` and `tests/integration`.
