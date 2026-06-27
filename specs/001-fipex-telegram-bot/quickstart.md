# Quickstart Validation Guide: Fipex Telegram Bot

This guide outlines the step-by-step procedures to run and validate the Fipex Telegram Bot feature end-to-end.

## 1. Prerequisites

- PostgreSQL service running (e.g. `postgres-fipex` via `docker-compose up -d postgres-fipex`).
- MLflow tracking server running (e.g. `docker-compose up -d mlflow`).
- Python virtual environment activated and dependencies installed:
  ```bash
  uv sync
  ```
- Environment variables configured in `.env`:
  ```bash
  TELEGRAM_BOT_TOKEN=your-telegram-token
  FIPEX_DB_URL=postgresql://fipex:fipex@localhost:5433/fipex
  MLFLOW_TRACKING_URI=http://localhost:5000
  ```

---

## 2. Step 1: Database Setup and Seeding Validation

### Execution
Run the data import script to read the Arrow dataset files and populate the PostgreSQL database:
```bash
python -m fipex_bot.cli db populate
```

### Verification
Run a verification query using Python to confirm rows are loaded and indexed:
```bash
python -c "
import sqlalchemy as sa
engine = sa.create_engine('postgresql://fipex:fipex@localhost:5433/fipex')
with engine.connect() as conn:
    count = conn.scalar(sa.text('SELECT count(*) FROM vehicles'))
    print(f'Total vehicles: {count}')
"
```
**Expected Outcome**: Output should display approximately `19,053,748` vehicles.

---

## 3. Step 2: Running Bot and Integration Verification

### Execution
Start the bot application in polling/dev mode:
```bash
python -m fipex_bot.cli bot start
```

### Verification Scenarios

#### Scenario A: Simple Price Query
1. Send Telegram message: `Qual o valor do Civic 2020?`
2. **Expected Response**: The bot returns the formatted FIPE pricing for the 2020 Honda Civic.
3. Check MLflow UI (`http://localhost:5000`): Verify a trace exists for the conversation, displaying the prompt, the agent reasoning span, the DB query tool span, and the final response.

#### Scenario B: Conversational Context
1. Send Telegram message: `Qual o valor do Civic 2020?`
2. Send follow-up: `E do modelo 2021?`
3. **Expected Response**: The bot recognizes the context is Honda Civic and returns the pricing for the 2021 model.

#### Scenario C: Observability Metadata
Query the MLflow traces using python:
```bash
python -c "
import mlflow
mlflow.set_tracking_uri('http://localhost:5000')
traces = mlflow.search_traces(
    filter_string=\"metadata.`mlflow.trace.user` = 'YOUR_CHAT_ID'\"
)
print(f'Found {len(traces)} traces for user.')
"
```
**Expected Outcome**: Displays the count of traced query sessions.
