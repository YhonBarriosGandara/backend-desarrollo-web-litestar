"""Pruebas unitarias para validar el esquema SQL inicial, semillas y su configuración Docker."""

import re
import sqlite3
from decimal import Decimal
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT_DIR / "sql" / "01_schema.sql"
SEED_FINCAS_PATH = ROOT_DIR / "sql" / "02_seed_fincas.sql"
COMPOSE_PATH = ROOT_DIR / "compose.yaml"

FINCA_COLUMNS = frozenset(
    "id nombre num_hectareas metros_cuadrados propietario capataz pais "
    "departamento ciudad produce_leche produce_cereales produce_frutas "
    "produce_verduras created_at updated_at".split()
)
USER_COLUMNS = frozenset("id name email password role status created_at updated_at".split())
EXPECTED_SEED_FINCA_NAMES = {
    "10000000-0000-0000-0000-000000000001": "Hacienda San Pedro",
    "10000000-0000-0000-0000-000000000002": "Finca Villa María",
    "10000000-0000-0000-0000-000000000003": "Hacienda El Paraíso",
    "10000000-0000-0000-0000-000000000004": "Finca La Esperanza",
    "10000000-0000-0000-0000-000000000005": "Agropecuaria Los Samanes",
    "10000000-0000-0000-0000-000000000006": "Finca El Recuerdo",
    "10000000-0000-0000-0000-000000000007": "Hacienda Santa Bárbara",
}


def _assert_no_hashes_or_hardcoded_credentials(sql_text: str) -> None:
    """Verifica ausencia de hashes de contraseña, correos electrónicos o credenciales fijas."""
    for forbidden_marker in ("$2a$", "$2b$", "$2y$", "$argon2", "@"):
        assert forbidden_marker not in sql_text
    assert not re.search(
        r"(password|secret|admin)\s*(=|DEFAULT)\s*'",
        sql_text,
        re.IGNORECASE,
    )


def test_schema_executes_idempotently_and_creates_expected_objects() -> None:
    """El DDL debe ejecutarse de forma idempotente creando tablas, columnas e índices."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with sqlite3.connect(":memory:") as conn:
        conn.executescript(schema_sql)
        conn.executescript(schema_sql)

        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        indexes = {
            r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")
        }
        finca_cols = {r[1] for r in conn.execute("PRAGMA table_info(fincas)")}
        user_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)")}

    assert {"users", "fincas"}.issubset(tables)
    assert {"idx_users_role", "idx_fincas_ciudad", "idx_fincas_departamento"}.issubset(indexes)
    assert finca_cols == FINCA_COLUMNS
    assert user_cols == USER_COLUMNS


def test_schema_contains_no_seeds_hashes_or_hardcoded_credentials() -> None:
    """El esquema DDL no debe incluir sentencias INSERT, hashes ni credenciales fijas."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    assert not re.search(r"\bINSERT\s+INTO\b", schema_sql, re.IGNORECASE)
    assert not re.search(r"\bVALUES\s*\(", schema_sql, re.IGNORECASE)
    _assert_no_hashes_or_hardcoded_credentials(schema_sql)


def test_seed_fincas_executes_idempotently_without_user_credentials() -> None:
    """El script de fincas debe ejecutarse de forma idempotente sin insertar usuarios."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    seed_sql = SEED_FINCAS_PATH.read_text(encoding="utf-8")

    assert not re.search(r"\bINSERT\s+INTO\s+users\b", seed_sql, re.IGNORECASE)
    assert [t.lower() for t in re.findall(r"\bINSERT\s+INTO\s+(\w+)", seed_sql, re.IGNORECASE)] == [
        "fincas"
    ]
    _assert_no_hashes_or_hardcoded_credentials(seed_sql)

    with sqlite3.connect(":memory:") as conn:
        for _ in range(2):
            conn.executescript(schema_sql)
            conn.executescript(seed_sql)

        finca_rows = conn.execute(
            "SELECT id, nombre, num_hectareas, metros_cuadrados, pais FROM fincas ORDER BY id"
        ).fetchall()
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    assert len(finca_rows) == 7
    assert user_count == 0
    assert {row[0]: row[1] for row in finca_rows} == EXPECTED_SEED_FINCA_NAMES
    for _, _, num_hectareas, metros_cuadrados, pais in finca_rows:
        assert pais == "Colombia"
        assert Decimal(str(metros_cuadrados)) == Decimal(str(num_hectareas)) * Decimal("10000")


def test_compose_mounts_initial_schema() -> None:
    """El archivo compose.yaml debe configurar PostgreSQL 16 y montar esquema y semilla inicial."""
    compose_content = COMPOSE_PATH.read_text(encoding="utf-8")
    compose_data = yaml.safe_load(compose_content)

    postgres_service = compose_data["services"]["postgres"]
    postgres_text = yaml.safe_dump(postgres_service)

    assert postgres_service["image"] == "postgres:16-alpine"
    assert (
        "./sql/01_schema.sql:/docker-entrypoint-initdb.d/01_schema.sql:ro"
        in postgres_service["volumes"]
    )
    assert (
        "./sql/02_seed_fincas.sql:/docker-entrypoint-initdb.d/02_seed_fincas.sql:ro"
        in postgres_service["volumes"]
    )
    assert "postgres_data" in compose_data["volumes"]
    assert "@" not in postgres_text
    assert "JWT_SECRET" not in postgres_text
    assert "neon.tech" not in compose_content
