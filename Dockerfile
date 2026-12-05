# Etapa de compilación e instalación de dependencias con uv.
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# Instalar primero solo las dependencias para aprovechar la caché de capas.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-install-project --no-dev

# Copiar el código fuente e instalar el paquete del proyecto en modo no editable.
COPY README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

# Etapa final de ejecución con usuario sin privilegios.
FROM python:3.12-slim AS runtime

WORKDIR /app

RUN groupadd --system appuser && useradd --system --gid appuser --create-home appuser

COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv
COPY --chown=appuser:appuser src ./src
COPY --chown=appuser:appuser sql ./sql

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "uvicorn fincas_backend.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8000}"]
