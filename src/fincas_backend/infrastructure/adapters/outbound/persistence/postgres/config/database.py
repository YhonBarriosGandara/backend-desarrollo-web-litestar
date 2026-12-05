"""Configuración asíncrona de motor, sesiones y esquema de base de datos PostgreSQL."""

import ssl
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.entities import Base

_ASYNCPG_SCHEME = "postgresql+asyncpg"
_LIBPQ_SSL_QUERY_PARAMS = frozenset({"sslmode", "channel_binding"})
_SSL_CONTEXT_MODES = frozenset({"require", "verify-ca", "verify-full"})


def prepare_async_database_config(database_url: str) -> tuple[str, dict[str, Any]]:
    """Normalizar parámetros SSL de la URL para compatibilidad con asyncpg y Neon."""
    normalized_url = database_url.strip()
    if not normalized_url:
        raise ValueError("La URL de base de datos no debe estar vacía.")

    parts = urlsplit(normalized_url)
    if parts.scheme != _ASYNCPG_SCHEME:
        return normalized_url, {}

    connect_args: dict[str, Any] = {}
    filtered_query: list[tuple[str, str]] = []
    sslmode: str | None = None

    # asyncpg.connect() rechaza parámetros libpq como sslmode o channel_binding en la query.
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        lowered_key = key.lower()
        if lowered_key == "sslmode":
            sslmode = value.strip().lower()
            continue
        if lowered_key in _LIBPQ_SSL_QUERY_PARAMS:
            continue
        filtered_query.append((key, value))

    if sslmode in _SSL_CONTEXT_MODES:
        connect_args["ssl"] = ssl.create_default_context()
    elif sslmode == "disable":
        connect_args["ssl"] = False

    clean_url = urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(filtered_query),
            parts.fragment,
        )
    )
    return clean_url, connect_args


def create_db_engine(database_url: str, *, echo: bool = False) -> AsyncEngine:
    """Crear el motor asíncrono SQLAlchemy adaptado a PostgreSQL o SQLite."""
    clean_url, connect_args = prepare_async_database_config(database_url)
    scheme = urlsplit(clean_url).scheme

    if scheme.startswith("sqlite"):
        return create_async_engine(clean_url, echo=echo, connect_args=connect_args)

    # pool_pre_ping previene conexiones obsoletas tras suspensiones serverless en Neon.
    return create_async_engine(
        clean_url,
        echo=echo,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Construir la fábrica de sesiones asíncronas sin expirar atributos al confirmar."""
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def init_schema(engine: AsyncEngine) -> None:
    """Crear de forma idempotente todas las tablas definidas en el metadata ORM."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
