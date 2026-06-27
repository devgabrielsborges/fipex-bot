"""
fipex_bot.db
============
PostgreSQL database engine, ORM model for the ``vehicles`` table, and bulk-import
seeder that streams the HuggingFace FIPE Arrow dataset into PostgreSQL using the
high-speed ``COPY`` protocol.
"""

from __future__ import annotations

import csv
import io
import logging
import os
from typing import Generator, Optional

import mlflow
from mlflow.entities import SpanType
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    text,
)
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

_engine: Optional[Engine] = None


def get_engine() -> Engine:
    """Return (and lazily create) the shared SQLAlchemy engine.

    Connection URL is read from the ``FIPEX_DB_URL`` environment variable.
    """
    global _engine
    if _engine is None:
        db_url = os.environ["FIPEX_DB_URL"]
        _engine = create_engine(db_url, pool_pre_ping=True)
    return _engine


# ---------------------------------------------------------------------------
# ORM / Core table definition
# ---------------------------------------------------------------------------

metadata = MetaData()

vehicles_table = Table(
    "vehicles",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("tipo_veiculo", String(50), nullable=False),
    Column("codigo_fipe", String(20), nullable=False),
    Column("nome_modelo", String(255), nullable=False),
    Column("nome_marca", String(100), nullable=False),
    Column("nome_combustivel", String(50), nullable=False),
    Column("sigla_combustivel", String(10), nullable=False),
    Column("ano_modelo", Integer, nullable=False),
    Column("zero_km", Boolean, nullable=False),
    Column("valor_centavos", BigInteger, nullable=False),
    Column("valor_formatado", String(50), nullable=False),
    Column("mes_referencia", Integer, nullable=False),
    Column("ano_referencia", Integer, nullable=False),
)

# Columns imported via COPY (id is SERIAL / auto-generated)
_COPY_COLUMNS = [
    "tipo_veiculo",
    "codigo_fipe",
    "nome_modelo",
    "nome_marca",
    "nome_combustivel",
    "sigla_combustivel",
    "ano_modelo",
    "zero_km",
    "valor_centavos",
    "valor_formatado",
    "mes_referencia",
    "ano_referencia",
]


# ---------------------------------------------------------------------------
# Schema initialisation
# ---------------------------------------------------------------------------


def create_schema() -> None:
    """Create the ``vehicles`` table and indexes if they do not exist."""
    engine = get_engine()
    metadata.create_all(engine)

    with engine.connect() as conn:
        conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vehicles_codigo_fipe
                    ON vehicles (codigo_fipe);
                """))
        conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vehicles_search
                    ON vehicles (nome_marca, nome_modelo, ano_modelo);
                """))
        conn.commit()
    logger.info("Schema and indexes created (or already exist).")


# ---------------------------------------------------------------------------
# Bulk seeder
# ---------------------------------------------------------------------------


def _iter_batches(
    dataset_name: str, batch_size: int
) -> Generator[list[dict], None, None]:
    """Yield batches of rows from the HuggingFace FIPE dataset."""
    from datasets import load_dataset  # imported here to keep top-level import light

    ds = load_dataset(dataset_name, split="train", streaming=True)
    batch: list[dict] = []
    for row in ds:
        batch.append(row)
        if len(batch) >= batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def _batch_to_csv_buffer(batch: list[dict]) -> io.StringIO:
    """Serialise a list of row dicts into a CSV buffer ready for COPY."""
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=_COPY_COLUMNS,
        extrasaction="ignore",
        quoting=csv.QUOTE_MINIMAL,
    )
    for row in batch:
        writer.writerow(row)
    buf.seek(0)
    return buf


@mlflow.trace(span_type=SpanType.TOOL, name="db.populate")
def populate_database(
    dataset_name: Optional[str] = None,
    batch_size: int = 100_000,
    truncate: bool = False,
) -> int:
    """Stream the FIPE dataset and bulk-COPY rows into PostgreSQL.

    Parameters
    ----------
    dataset_name:
        HuggingFace dataset identifier. Falls back to the ``FIPEX_DATASET_NAME``
        environment variable when *None*.
    batch_size:
        Number of rows to process per COPY round-trip (default 100 000).
    truncate:
        When *True*, truncate the ``vehicles`` table before importing.

    Returns
    -------
    int
        Total number of rows inserted.
    """
    if dataset_name is None:
        dataset_name = os.environ["FIPEX_DATASET_NAME"]

    engine = get_engine()
    create_schema()

    raw_conn = engine.raw_connection()
    try:
        cursor = raw_conn.cursor()

        if truncate:
            cursor.execute("TRUNCATE TABLE vehicles RESTART IDENTITY;")
            logger.info("vehicles table truncated.")

        cols_sql = ", ".join(_COPY_COLUMNS)
        copy_sql = f"COPY vehicles ({cols_sql}) FROM STDIN WITH (FORMAT CSV)"

        total = 0
        for i, batch in enumerate(_iter_batches(dataset_name, batch_size)):
            buf = _batch_to_csv_buffer(batch)
            cursor.copy_expert(copy_sql, buf)
            total += len(batch)
            logger.info(
                "Batch %d: inserted %d rows (total: %d).", i + 1, len(batch), total
            )

        raw_conn.commit()
        logger.info("Population complete. Total rows inserted: %d", total)
        return total
    finally:
        raw_conn.close()


# ---------------------------------------------------------------------------
# Query tool  (T009 — implemented here, decorated in agent.py)
# ---------------------------------------------------------------------------


@mlflow.trace(span_type=SpanType.TOOL, name="db.get_vehicle_prices")
def get_vehicle_prices(
    brand: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
    fipe_code: Optional[str] = None,
    limit: int = 10,
) -> list[dict]:
    """Read-only query against the ``vehicles`` table.

    At least one filter parameter should be provided for meaningful results.
    Returns up to *limit* records as plain dictionaries.
    """
    engine = get_engine()

    conditions: list[str] = []
    params: dict = {}

    if fipe_code:
        conditions.append("codigo_fipe = :fipe_code")
        params["fipe_code"] = fipe_code

    if brand:
        conditions.append("nome_marca ILIKE :brand")
        params["brand"] = f"%{brand}%"

    if model:
        conditions.append("nome_modelo ILIKE :model")
        params["model"] = f"%{model}%"

    if year:
        conditions.append("ano_modelo = :year")
        params["year"] = year

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = text(f"""
        SELECT
            tipo_veiculo,
            codigo_fipe,
            nome_modelo,
            nome_marca,
            nome_combustivel,
            sigla_combustivel,
            ano_modelo,
            zero_km,
            valor_formatado,
            mes_referencia,
            ano_referencia
        FROM vehicles
        {where}
        ORDER BY ano_referencia DESC, mes_referencia DESC, ano_modelo DESC
        LIMIT :limit
        """)
    params["limit"] = limit

    with engine.connect() as conn:
        rows = conn.execute(sql, params).mappings().all()

    return [dict(row) for row in rows]
