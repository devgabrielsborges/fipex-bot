# Tasks: Fipex Telegram Bot

**Input**: Design documents from `/specs/001-fipex-telegram-bot/`

**Prerequisites**: [plan.md](file:///home/bg/dev/fipex-bot/specs/001-fipex-telegram-bot/plan.md), [spec.md](file:///home/bg/dev/fipex-bot/specs/001-fipex-telegram-bot/spec.md), [research.md](file:///home/bg/dev/fipex-bot/specs/001-fipex-telegram-bot/research.md), [data-model.md](file:///home/bg/dev/fipex-bot/specs/001-fipex-telegram-bot/data-model.md), [contracts/db_tool.json](file:///home/bg/dev/fipex-bot/specs/001-fipex-telegram-bot/contracts/db_tool.json)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g. US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Initialize package structure and skeleton files under `src/fipex_bot/__init__.py`
- [ ] T002 [P] Verify dependency configuration and settings in `pyproject.toml`
- [ ] T003 [P] Add the secondary PostgreSQL service configuration in `docker-compose.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Define SQLAlchemy PostgreSQL database engine and `vehicles` table model in `src/fipex_bot/db.py`
- [ ] T005 [P] Implement database seeding/population tool to import Arrow data into Postgres via bulk COPY in `src/fipex_bot/db.py`
- [ ] T006 [P] Implement model configuration loader with env resolution in `src/fipex_bot/config/__init__.py`
- [ ] T007 Configure CLI entry point structure to parse database setup and bot start commands in `src/fipex_bot/cli.py`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Conversational Vehicle FIPE Query (Priority: P1) 🎯 MVP

**Goal**: Enable users to query vehicle FIPE details in natural language using the database query tool.

**Independent Test**: Send query "Qual o valor do Civic 2020?" and receive the correct formatted FIPE value from database.

### Tests for User Story 1

- [ ] T008 [P] [US1] Create integration test for FIPE query DB tool and model interaction in `tests/integration/test_db.py`

### Implementation for User Story 1

- [ ] T009 [US1] Implement database query tool function matching schema in `src/fipex_bot/db.py`
- [ ] T010 [US1] Define the FIPE OpenAI Agent with instructions and database query tool in `src/fipex_bot/agent.py`
- [ ] T011 [US1] Implement Telegram message update handler that routes user queries to the agent in `src/fipex_bot/cli.py`
- [ ] T012 [US1] Decorate agent execution and database functions with MLflow tracing in `src/fipex_bot/agent.py`

**Checkpoint**: User Story 1 is fully functional and testable independently.

---

## Phase 4: User Story 2 - Context-Aware Conversation (Priority: P2)

**Goal**: Retain conversation context across turns to resolve relative parameters (e.g. "E do modelo 2021?").

**Independent Test**: Query Civic 2020 followed by "E do modelo 2021?" and verify correct 2021 FIPE retrieval.

### Tests for User Story 2

- [ ] T013 [P] [US2] Create unit test for conversation session tracking in `tests/unit/test_session.py`

### Implementation for User Story 2

- [ ] T014 [US2] Implement conversational session wrapper using SQLiteSession in `src/fipex_bot/session.py`
- [ ] T015 [US2] Update the Telegram update handler to load, append, and save user chat sessions in `src/fipex_bot/cli.py`
- [ ] T016 [US2] Tag MLflow traces with user and session metadata during execution in `src/fipex_bot/agent.py`

**Checkpoint**: User Story 1 and 2 work together, retaining conversation context.

---

## Phase 5: User Story 3 - Session Separation (Priority: P3)

**Goal**: Ensure user chats are isolated from each other.

**Independent Test**: Send concurrent queries from two chat IDs and verify contexts do not mix.

### Tests for User Story 3

- [ ] T017 [P] [US3] Create integration test for multi-user session separation in `tests/integration/test_agent.py`

### Implementation for User Story 3

- [ ] T018 [US3] Update the session loading logic to index sessions by unique chat ID (user phone/number identifier) in `src/fipex_bot/session.py`

**Checkpoint**: All user stories are functional and isolated.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final formatting, verification, and code quality tasks

- [ ] T019 [P] Run code formatting and style check using ruff in `pyproject.toml`
- [ ] T020 Run quickstart validation scenarios to confirm end-to-end functionality in `specs/001-fipex-telegram-bot/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup completion; blocks all user stories.
- **User Stories (Phases 3-5)**: Depends on Foundational phase completion. Must run in priority order (P1 -> P2 -> P3) for sequential focus, or in parallel where tasks are marked [P].
- **Polish (Phase 6)**: Depends on all user stories being completed.

### Parallel Opportunities

- Setup tasks `T002`, `T003` can run in parallel.
- Foundational tasks `T005`, `T006` can run in parallel.
- Test tasks `T008`, `T013`, `T017` are independent and can be set up in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch integration test boilerplate
Task: "Create integration test for FIPE query DB tool and model interaction in tests/integration/test_db.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (import data, construct database structure).
3. Complete Phase 3: User Story 1 (implements basic query loop and MLflow tracking).
4. Run integration tests to validate MVP.
