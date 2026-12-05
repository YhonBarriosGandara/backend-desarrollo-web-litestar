-- =============================================================================
-- Esquema DDL inicial para PostgreSQL: gestión de usuarios y fincas.
-- Script idempotente apto para inicialización limpia de base de datos.
-- =============================================================================

-- Tabla de usuarios del sistema y credenciales cifradas.
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('ADMIN', 'MEMBER', 'REVIEWER')),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'PENDING', 'BLOCKED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de fincas registradas con ubicación, superficie y producción.
CREATE TABLE IF NOT EXISTS fincas (
    id VARCHAR(36) PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    num_hectareas NUMERIC(12, 2) NOT NULL CHECK (num_hectareas > 0),
    metros_cuadrados NUMERIC(14, 2) NOT NULL CHECK (metros_cuadrados > 0),
    propietario VARCHAR(100) NOT NULL,
    capataz VARCHAR(100) NOT NULL,
    pais VARCHAR(60) NOT NULL DEFAULT 'Colombia',
    departamento VARCHAR(60) NOT NULL,
    ciudad VARCHAR(60) NOT NULL,
    produce_leche BOOLEAN NOT NULL DEFAULT FALSE,
    produce_cereales BOOLEAN NOT NULL DEFAULT FALSE,
    produce_frutas BOOLEAN NOT NULL DEFAULT FALSE,
    produce_verduras BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Índices de consulta para filtros frecuentes por rol y ubicación.
CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);
CREATE INDEX IF NOT EXISTS idx_fincas_ciudad ON fincas (ciudad);
CREATE INDEX IF NOT EXISTS idx_fincas_departamento ON fincas (departamento);
