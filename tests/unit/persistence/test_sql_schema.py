"""Pruebas unitarias para validar el esquema SQL inicial y su configuración Docker."""

import re
import sqlite3
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT_DIR / "sql" / "01_schema.sql"
COMPOSE_PATH = ROOT_DIR / "compose.yaml"

FINCA_COLUMNS = frozenset(
    "id nombre num_hectareas metros_cuadrados propietario capataz pais "
    "departamento ciudad produce_leche produce_cereales produce_frutas "
    "produce_verduras created_at updated_at".split()
)
USER_COLUMNS = frozenset("id name email password role status created_at updated_at".split())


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
    for forbidden_marker in ("$2a$", "$2b$", "$2y$", "$argon2", "@"):
        assert forbidden_marker not in schema_sql
    assert not re.search(
        r"(password|secret|admin)\s*(=|DEFAULT)\s*'",
        schema_sql,
        re.IGNORECASE,
    )


def test_compose_mounts_initial_schema() -> None:
    """El archivo compose.yaml debe configurar PostgreSQL 16 y montar 01_schema.sql."""
    compose_content = COMPOSE_PATH.read_text(encoding="utf-8")
    compose_data = yaml.safe_load(compose_content)

    postgres_service = compose_data["services"]["postgres"]
    postgres_text = yaml.safe_dump(postgres_service)

    assert postgres_service["image"] == "postgres:16-alpine"
    assert (
        "./sql/01_schema.sql:/docker-entrypoint-initdb.d/01_schema.sql:ro"
        in postgres_service["volumes"]
    )
    assert "postgres_data" in compose_data["volumes"]
    assert "@" not in postgres_text
    assert "JWT_SECRET" not in postgres_text
    assert "neon.tech" not in compose_content
