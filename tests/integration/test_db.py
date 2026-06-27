"""
tests/integration/test_db.py
============================
Integration tests for the FIPE database seeder and query tool.

These tests require a live PostgreSQL instance reachable via the
``FIPEX_DB_URL`` environment variable.  They are skipped automatically
when the variable is not set.

Run with:
    pytest tests/integration/test_db.py -v
"""

from __future__ import annotations

import os

import pytest
import sqlalchemy as sa

# Skip entire module if no DB URL is configured.
pytestmark = pytest.mark.skipif(
    not os.environ.get("FIPEX_DB_URL"),
    reason="FIPEX_DB_URL not set — skipping DB integration tests.",
)


@pytest.fixture(scope="module")
def engine():
    """Return a SQLAlchemy engine connected to the test FIPE database."""
    from fipex_bot.db import get_engine

    return get_engine()


@pytest.fixture(scope="module", autouse=True)
def setup_schema(engine):
    """Ensure the vehicles table and indexes exist before any test runs."""
    from fipex_bot.db import create_schema

    create_schema()


class TestSchemaCreation:
    """Verify that create_schema() produces the expected table structure."""

    def test_vehicles_table_exists(self, engine):
        with engine.connect() as conn:
            result = conn.scalar(
                sa.text(
                    "SELECT EXISTS ("
                    "  SELECT 1 FROM information_schema.tables"
                    "  WHERE table_name = 'vehicles'"
                    ")"
                )
            )
        assert result is True, "vehicles table should exist after create_schema()"

    def test_search_index_exists(self, engine):
        with engine.connect() as conn:
            result = conn.scalar(
                sa.text(
                    "SELECT EXISTS ("
                    "  SELECT 1 FROM pg_indexes"
                    "  WHERE indexname = 'idx_vehicles_search'"
                    ")"
                )
            )
        assert result is True, "Composite search index should exist"

    def test_fipe_code_index_exists(self, engine):
        with engine.connect() as conn:
            result = conn.scalar(
                sa.text(
                    "SELECT EXISTS ("
                    "  SELECT 1 FROM pg_indexes"
                    "  WHERE indexname = 'idx_vehicles_codigo_fipe'"
                    ")"
                )
            )
        assert result is True, "FIPE code index should exist"


class TestGetVehiclePrices:
    """Integration tests for the get_vehicle_prices query tool."""

    @pytest.fixture(autouse=True)
    def seed_minimal_rows(self, engine):
        """Insert a few known rows so query tests have predictable data."""
        with engine.begin() as conn:
            conn.execute(
                sa.text(
                    "DELETE FROM vehicles WHERE codigo_fipe IN ('000001-1', '000002-2')"
                )
            )
            conn.execute(sa.text("""
                    INSERT INTO vehicles
                        (tipo_veiculo, codigo_fipe, nome_modelo, nome_marca,
                         nome_combustivel, sigla_combustivel, ano_modelo,
                         zero_km, valor_centavos, valor_formatado,
                         mes_referencia, ano_referencia)
                    VALUES
                        ('carros', '000001-1', 'Civic', 'Honda',
                         'Gasolina', 'G', 2020, false, 9500000, 'R$ 95.000,00',
                         1, 2024),
                        ('carros', '000002-2', 'Civic', 'Honda',
                         'Gasolina', 'G', 2021, false, 10000000, 'R$ 100.000,00',
                         1, 2024)
                    """))

    def test_query_by_brand_and_model(self):
        from fipex_bot.db import get_vehicle_prices

        results = get_vehicle_prices(brand="Honda", model="Civic")
        assert len(results) >= 2
        brands = {r["nome_marca"] for r in results}
        assert "Honda" in brands

    def test_query_by_year_filters_correctly(self):
        from fipex_bot.db import get_vehicle_prices

        results = get_vehicle_prices(brand="Honda", model="Civic", year=2020)
        assert all(r["ano_modelo"] == 2020 for r in results)

    def test_query_by_fipe_code(self):
        from fipex_bot.db import get_vehicle_prices

        results = get_vehicle_prices(fipe_code="000001-1")
        assert len(results) == 1
        assert results[0]["codigo_fipe"] == "000001-1"

    def test_result_schema(self):
        """Verify the response dict contains the expected keys."""
        from fipex_bot.db import get_vehicle_prices

        results = get_vehicle_prices(brand="Honda")
        assert results, "Expected at least one result"
        expected_keys = {
            "tipo_veiculo",
            "codigo_fipe",
            "nome_modelo",
            "nome_marca",
            "nome_combustivel",
            "sigla_combustivel",
            "ano_modelo",
            "zero_km",
            "valor_formatado",
            "mes_referencia",
            "ano_referencia",
        }
        assert expected_keys.issubset(results[0].keys())

    def test_empty_query_returns_limited_results(self):
        from fipex_bot.db import get_vehicle_prices

        results = get_vehicle_prices(limit=5)
        assert len(results) <= 5
