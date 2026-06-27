# Quickstart Validation Guide: Fipex Telegram Bot

This guide outlines the step-by-step procedures to run and validate the Fipex Telegram Bot feature end-to-end.

## 1. Prerequisites

- Copy `.env.example` to `.env` and fill in your values:
  ```bash
  cp .env.example .env
  # Edit .env with your real credentials
  ```
- Required environment variables in `.env`:
  ```bash
  FIPEX_DB_URL=postgresql://fipex:fipex@localhost:5433/fipex
  TELEGRAM_BOT_TOKEN=<your-telegram-bot-token>
  MLFLOW_TRACKING_URI=http://localhost:5000
  FIPEX_DATASET_NAME=alanwgt/fipex-veiculos-brasil
  ```
- Start the required services:
  ```bash
  docker compose up -d postgres-fipex mlflow
  ```
- Install dependencies:
  ```bash
  uv sync
  ```

---

## 2. Step 1: Database Setup and Seeding Validation

### Schema Setup

Create the `vehicles` table and indexes:

```bash
fipex-bot db setup
```

**Expected Output**: `Database schema ready.`

### Data Population

Stream the FIPE dataset into PostgreSQL (≈19M rows, may take several minutes):

```bash
fipex-bot db populate
```

**Expected Output**: `Population complete. Total rows inserted: 19053748`

> **Tip**: Use `--batch-size 50000` on memory-constrained machines.
> Use `--truncate` to restart from scratch.

### Verification

Confirm row count via Python (uses `$FIPEX_DB_URL`):

```bash
python -c "
import os, sqlalchemy as sa
engine = sa.create_engine(os.environ['FIPEX_DB_URL'])
with engine.connect() as conn:
    count = conn.scalar(sa.text('SELECT count(*) FROM vehicles'))
    print(f'Total vehicles: {count}')
"
```

**Expected Outcome**: Output displays approximately `19,053,748` vehicles.

---

## 3. Step 2: Running Bot and Integration Verification

### Execution

Start the bot in polling/dev mode:

```bash
fipex-bot bot start
```

### Verification Scenarios

#### Scenario A: Simple Price Query

1. Send Telegram message: `Qual o valor do Civic 2020?`
2. **Expected Response**: The bot returns the formatted FIPE pricing for the 2020 Honda Civic.
3. Check MLflow UI (`$MLFLOW_TRACKING_URI`): Verify a trace exists for the conversation, displaying the prompt, the agent reasoning span, the DB query tool span, and the final response.

#### Scenario B: Conversational Context

1. Send Telegram message: `Qual o valor do Civic 2020?`
2. Send follow-up: `E do modelo 2021?`
3. **Expected Response**: The bot recognizes the context is Honda Civic and returns the pricing for the 2021 model.

#### Scenario C: Observability Metadata

Query the MLflow traces using Python (uses `$MLFLOW_TRACKING_URI`):

```bash
python -c "
import os, mlflow
mlflow.set_tracking_uri(os.environ['MLFLOW_TRACKING_URI'])
traces = mlflow.search_traces(
    filter_string=\"metadata.\`mlflow.trace.user\` = 'YOUR_CHAT_ID'\"
)
print(f'Found {len(traces)} traces for user.')
"
```

**Expected Outcome**: Displays the count of traced query sessions for the specified chat ID.

---

## 4. Validation Status (2026-06-27)

| Step                                  | Command                                    | Result                                        |
| ------------------------------------- | ------------------------------------------ | --------------------------------------------- |
| DB schema created                     | `fipex-bot db setup`                     | ✅ Passed — table + 2 indexes created        |
| Integration tests (schema + query)    | `pytest tests/integration/test_db.py`    | ✅ 8/8 passed                                 |
| Integration tests (session isolation) | `pytest tests/integration/test_agent.py` | ✅ 2/2 passed                                 |
| Unit tests                            | `pytest tests/unit/`                     | ✅ 14/14 passed                               |
| DB population                         | `fipex-bot db populate`                  | ⏳ Requires FIPEX_DATASET_NAME on HuggingFace |
| Bot end-to-end (Scenario A-C)         | `fipex-bot bot start`                    | ⏳ Requires full dataset + live LLM           |
