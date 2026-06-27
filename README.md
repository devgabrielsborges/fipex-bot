# 🚗 Fipex Bot

> **Telegram bot that answers vehicle FIPE pricing queries in natural language.**
>
> Powered by an AI agent (`openai-agents` + LiteLLM), backed by a PostgreSQL database with ~19 million FIPE vehicle pricing records, and fully observable via MLflow tracing.

---

## Features

- 💬 **Natural language queries** — ask about any vehicle in plain Portuguese
- 🔍 **FIPE database search** — queries 19M+ records by brand, model, year, or FIPE code
- 🧠 **Conversational context** — remembers previous turns per user (e.g. "E do modelo 2021?")
- 👥 **Multi-user isolation** — each Telegram chat has its own independent session
- 📊 **Full observability** — every agent turn, tool call, and DB fetch is traced via MLflow
- ⚡ **Fast seeding** — bulk COPY imports the full dataset in under 60 seconds

---

## Architecture

```
Telegram User
     │
     ▼
python-telegram-bot (polling)
     │
     ▼
fipex_bot.agent  ──► get_vehicle_prices()  ──► PostgreSQL (FIPE data)
     │                       │
     ▼                       ▼
SQLiteSession          MLflow Tracing
(per chat_id)        (agent + DB spans)
```

**Stack:**

- **Language**: Python ≥ 3.13
- **Bot framework**: `python-telegram-bot`
- **Agent**: `openai-agents` with LiteLLM backend (configurable model via `models.yaml`)
- **Database**: PostgreSQL 16 (FIPE data) + SQLite (session history)
- **Observability**: MLflow 3.14 with MinIO artifact storage
- **Infrastructure**: Docker Compose

---

## Quick Start

### 1. Clone & install dependencies

```bash
git clone <repo-url>
cd fipex-bot
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your values — see Environment Variables below
```

### 3. Start services

```bash
docker compose up -d postgres-fipex mlflow
```

### 4. Set up the database schema

```bash
fipex-bot db setup
```

### 5. Seed the FIPE dataset (~19M rows)

```bash
fipex-bot db populate
```

> This streams the dataset from HuggingFace in 100k-row batches via PostgreSQL `COPY`.
> Use `--batch-size 50000` on memory-constrained machines.

### 6. Start the bot

```bash
fipex-bot bot start
```

Your bot is now live at [@Fipex_bot](https://t.me/Fipex_bot) 🎉

---

## CLI Reference

```
fipex-bot COMMAND [options]

Commands:
  db setup                  Create the vehicles table and indexes
  db populate               Bulk-import the FIPE dataset into PostgreSQL
    --dataset DATASET       HuggingFace dataset name (or FIPEX_DATASET_NAME)
    --batch-size N          Rows per COPY batch (default: 100 000)
    --truncate              Truncate the table before importing
  bot start                 Start the bot in long-polling mode
```

---

## Environment Variables

All configuration is driven by environment variables. Copy `.env.example` to `.env`:

| Variable                   | Description                                     | Example                                           |
| -------------------------- | ----------------------------------------------- | ------------------------------------------------- |
| `FIPEX_DB_URL`           | PostgreSQL connection URL for FIPE data         | `postgresql://fipex:fipex@localhost:5433/fipex` |
| `FIPEX_DB_NAME`          | FIPE database name (for Docker)                 | `fipex`                                         |
| `FIPEX_DB_USER`          | FIPE database user                              | `fipex`                                         |
| `FIPEX_DB_PASSWORD`      | FIPE database password                          | `fipex`                                         |
| `FIPEX_DB_PORT`          | FIPE database host port                         | `5433`                                          |
| `TELEGRAM_BOT_TOKEN`     | Bot token from[@BotFather](https://t.me/BotFather) | `123456:ABC...`                                 |
| `MLFLOW_TRACKING_URI`    | MLflow server URL                               | `http://localhost:5000`                         |
| `FIPEX_DATASET_NAME`     | HuggingFace dataset identifier                  | `fipex/fipe-dataset`                            |
| `FIPEX_SESSION_DB_PATH`  | SQLite file path for session storage            | `sessions.db`                                   |
| `FIPEX_MODEL_NAME`       | Model name from`models.yaml` (optional)       | `nemotron`                                      |
| `NVIDIA_API_KEY`         | API key for the configured LLM                  | `nvapi-...`                                     |
| `POSTGRES_DB`            | MLflow PostgreSQL database                      | `mlflow`                                        |
| `POSTGRES_USER`          | MLflow PostgreSQL user                          | `mlflow`                                        |
| `POSTGRES_PASSWORD`      | MLflow PostgreSQL password                      | `mlflow`                                        |
| `POSTGRES_PORT`          | MLflow PostgreSQL internal port                 | `5432`                                          |
| `MINIO_ROOT_USER`        | MinIO admin user                                | `minioadmin`                                    |
| `MINIO_ROOT_PASSWORD`    | MinIO admin password                            | `minioadmin`                                    |
| `MINIO_PORT`             | MinIO API port                                  | `9070`                                          |
| `MINIO_CONSOLE_PORT`     | MinIO console port                              | `9071`                                          |
| `MLFLOW_PORT`            | MLflow server port                              | `5000`                                          |
| `MLFLOW_BUCKET`          | S3 bucket name for MLflow artifacts             | `mlflow`                                        |
| `MLFLOW_S3_ENDPOINT_URL` | MinIO S3 endpoint (internal)                    | `http://minio:9070`                             |

---

## Model Configuration

Models are defined in [`src/fipex_bot/config/models.yaml`](src/fipex_bot/config/models.yaml).
API keys are referenced via `os.environ/VAR_NAME` — never hardcoded.

```yaml
model_list:
  - model_name: nemotron
    litellm_params:
      model: "nvidia/nemotron-3-ultra-550b-a55b"
      base_url: "https://integrate.api.nvidia.com/v1"
      api_key: "os.environ/NVIDIA_API_KEY"
      temperature: 1
      top_p: 0.95
      max_tokens: 16384
```

To switch models, add a new entry and set `FIPEX_MODEL_NAME` accordingly.

---

## Project Structure

```
fipex-bot/
├── src/fipex_bot/
│   ├── __init__.py          # Package init
│   ├── cli.py               # CLI entry point (db setup/populate, bot start)
│   ├── agent.py             # FIPE AI agent + MLflow tracing
│   ├── db.py                # SQLAlchemy model, bulk COPY seeder, query tool
│   ├── session.py           # Per-user SQLiteSession wrapper
│   └── config/
│       ├── __init__.py      # Model config loader with env-var resolution
│       └── models.yaml      # LiteLLM model definitions
├── tests/
│   ├── integration/
│   │   ├── test_db.py       # DB schema + query tool (requires live DB)
│   │   └── test_agent.py    # Session isolation tests
│   └── unit/
│       ├── test_config.py   # Config loader unit tests
│       └── test_session.py  # Session management unit tests
├── specs/001-fipex-telegram-bot/   # Feature specification docs
├── docker-compose.yml       # Services: postgres, postgres-fipex, minio, mlflow
├── Dockerfile.mlflow        # MLflow server image
├── pyproject.toml           # Project metadata + tool config
└── .env.example             # Environment variable template
```

---

## Running Tests

```bash
# Unit tests (no services required)
uv run pytest tests/unit/ -v

# Integration tests (requires FIPEX_DB_URL pointing to a live database)
uv run pytest tests/integration/ -v

# All tests
uv run pytest -v
```

---

## Observability

Every conversation turn is traced in MLflow with:

- Agent reasoning spans
- `get_vehicle_prices` tool call spans (with DB query parameters)
- Metadata tags: `mlflow.trace.user` and `mlflow.trace.session`

Access the MLflow UI at `$MLFLOW_TRACKING_URI` (default: `http://localhost:5000`).

Search traces by user:

```python
import os, mlflow
mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
traces = mlflow.search_traces(
    filter_string="metadata.`mlflow.trace.user` = '<chat_id>'"
)
```

---

## Development

```bash
# Install dev dependencies
uv sync

# Install pre-commit hooks
uv run pre-commit install

# Run linter + formatter
uv run ruff check src/ tests/
uv run ruff format src/ tests/

# Type checking
uv run mypy src/ --ignore-missing-imports
```

Pre-commit hooks run **isort**, **black**, **mypy**, and **vulture** on every commit.

---

## License

MIT
