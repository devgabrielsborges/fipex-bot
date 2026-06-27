# Research: Fipex Telegram Bot

This document outlines the research and architectural decisions made for the Fipex Telegram Bot implementation.

## 1. Efficient Database Population

### Decision
Use Python's `datasets` (or `pyarrow`) library to read raw Arrow files in batches, convert them into memory-efficient CSV/TSV buffers, and perform a bulk COPY into PostgreSQL using `psycopg2` via the `copy_expert` interface.

### Rationale
- **Performance**: Inserting 19 million rows row-by-row or using standard SQLAlchemy ORM inserts would take hours. PostgreSQL `COPY` is optimized for high-speed bulk ingestion and can import millions of rows in seconds.
- **Memory Footprint**: Reading the entire dataset into memory (which requires >1.4 GB) could cause out-of-memory errors on small servers. Batching via the HF `datasets` library keeps the memory utilization low (e.g., streaming in chunks of 100,000 rows).

### Alternatives Considered
- **SQLAlchemy Bulk Inserts**: Still relatively slow due to python-to-SQL layer processing.
- **Pandas `to_sql`**: Simple to write, but creates overhead when serializing datatypes, and can be slow for very large tables unless using a custom insert method.

---

## 2. Session Management

### Decision
Use the `agents.memory.sqlite_session.SQLiteSession` class provided by the `openai-agents` (`agents`) library. A local SQLite database (`sessions.db`) will persist session messages across bot restarts. The session ID will be derived from the user's unique identifier (phone number or telegram user ID).

### Rationale
- **Native Integration**: `SQLiteSession` implements the `Session` interface expected by the `Runner` of the `agents` library.
- **Persistence**: Ensures conversation histories survive application updates or restarts.
- **Simplicity**: No need to spin up Redis or write custom file-based serialization logic.

### Alternatives Considered
- **In-Memory Dict Session**: Extremely simple, but conversation history is lost on bot crash or restart.
- **PostgreSQL Session Storage**: Avoided to prevent mixing operational transaction logs with ephemeral chat history data in the same DB instance.

---

## 3. Observability & Tracing

### Decision
Integrate MLflow tracing using `mlflow.openai.autolog()` / `mlflow.litellm.autolog()` for automatic LLM tracing. For database tools, apply the `@mlflow.trace(span_type=SpanType.TOOL)` decorator. Additionally, update each trace dynamically with the user's identifier:
```python
mlflow.update_current_trace(
    metadata={
        "mlflow.trace.user": phone_number,
        "mlflow.trace.session": session_id,
    }
)
```

### Rationale
- **Compliance**: Follows the `.agents` skills specifications for MLflow tracing.
- **Granularity**: Auto-logging handles details of model prompts, tokens, and latency, while custom decorators capture database query execution.
- **Searchability**: Adding metadata labels allows filtering traces by user and session inside the MLflow UI.
