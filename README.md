# Fincas & Users API — Backend Litestar con Arquitectura Hexagonal

API REST v1 desarrollada en Python con **Litestar**, **SQLAlchemy Async (`asyncpg`)**, **PostgreSQL** y **Arquitectura Hexagonal** para el **Examen Final de Desarrollo Web (Grupo A1, Universidad de Cartagena - CTEV — Ejercicio N.º 4: Fincas y Usuarios)**. Implementa autenticación JWT Bearer, control de acceso por roles (`ADMIN`, `MEMBER`, `REVIEWER`), operaciones CRUDL completas para usuarios y fincas, documentación OpenAPI/Swagger y despliegue en contenedores.

---

## Inicio rápido local

1. **Instalar dependencias** (Python 3.12+ y `uv`):

   ```bash
   uv sync
   ```

2. **Levantar PostgreSQL local** usando `compose.yaml`:

   ```bash
   docker compose up -d postgres
   ```

3. **Crear el archivo de entorno** desde la plantilla y definir un `JWT_SECRET` seguro (mínimo 32 caracteres):

   ```bash
   cp .env.example .env
   ```

4. **Sembrar el usuario administrador inicial** (script idempotente; las credenciales se pasan solo por entorno):

   ```bash
   ADMIN_NAME="Administrador" \
   ADMIN_EMAIL="<ADMIN_EMAIL>" \
   ADMIN_PASSWORD="<ADMIN_PASSWORD>" \
   uv run fincas-seed-admin
   ```

5. **Iniciar la API en modo desarrollo** (`http://localhost:8000`):

   ```bash
   uv run uvicorn fincas_backend.main:create_app --factory --reload
   ```

6. **Verificar disponibilidad**: abra `http://localhost:8000/health` (debe responder `{"status":"ok",...}`) y `http://localhost:8000/docs/swagger`.

> [!NOTE]
> Al arrancar la aplicación, `init_schema` crea las tablas de forma idempotente; también dispone del DDL explícito en [`sql/01_schema.sql`](sql/01_schema.sql).

---

## Arquitectura Hexagonal

La regla de dependencia apunta siempre hacia el centro: **`infrastructure/` → `application/` → `domain/`**. El dominio y la aplicación permanecen en Python puro, sin dependencias de Litestar, Pydantic, SQLAlchemy, PyJWT ni bcrypt.

| Capa | Ruta (`src/fincas_backend/`) | Responsabilidad principal | Regla de dependencia |
|---|---|---|---|
| **Dominio** | `domain/` | Modelos (`UserModel`, `FincaModel`), objetos de valor, enumeraciones (`UserRole`, `UserStatus`), constantes, excepciones y puertos | Python puro; cero imports externos |
| **Aplicación** | `application/` | Casos de uso CRUDL y autenticación, DTOs internos, mappers y puertos de entrada/salida | Solo importa `domain/` y `common/` |
| **Infraestructura** | `infrastructure/` | Controladores REST v1, middleware JWT, guards RBAC, repositorios PostgreSQL/SQLAlchemy, bcrypt/PyJWT, `AppSettings`, DI `AppContainer` y CLI `seed_admin` | Adapta puertos hacia fuera/dentro |
| **Común** | `common/` | Primitivas y utilidades compartidas sin acoplamiento de framework | Python puro |

### Reglas de negocio destacadas (Ejercicio N.º 4: Fincas)

- `POST /api/v1/fincas` recibe **12 campos en `snake_case`**: `id` (opcional; genera UUID si se omite), `nombre`, `num_hectareas`, `propietario`, `capataz`, `pais` (por defecto `"Colombia"`), `departamento`, `ciudad`, `produce_leche`, `produce_cereales`, `produce_frutas` y `produce_verduras`.
- El dominio valida `num_hectareas > 0` y calcula automáticamente `metros_cuadrados = num_hectareas * 10000`.

---

## Endpoints API v1 y Matriz de Permisos RBAC

Todas las rutas protegidas requieren el encabezado `Authorization: Bearer <token>` emitido por `POST /api/v1/auth/login`.

| Recurso / Método | Ruta | Acceso / Roles permitidos | Códigos HTTP esperados |
|---|---|---|---|
| `GET` | `/health` | Pública (`noauth`) | `200` |
| `GET` | `/api/v1/health` | Pública (`noauth`) | `200` |
| `GET` | `/docs/swagger`, `/docs/openapi.json` | Pública (`noauth`) | `200` |
| `POST` | `/api/v1/auth/register` | Pública (crea `MEMBER` `ACTIVE`) | `201`, `400`, `409` |
| `POST` | `/api/v1/auth/login` | Pública (devuelve JWT Bearer) | `200`, `400`, `401` |
| `POST` | `/api/v1/users` | `ADMIN` | `201`, `400`, `401`, `403`, `409` |
| `GET` | `/api/v1/users` | `ADMIN`, `REVIEWER` | `200`, `401`, `403` |
| `GET` | `/api/v1/users/{user_id}` | `ADMIN`, `REVIEWER` | `200`, `401`, `403`, `404` |
| `PUT` | `/api/v1/users/{user_id}` | `ADMIN` | `200`, `400`, `401`, `403`, `404`, `409` |
| `DELETE` | `/api/v1/users/{user_id}` | `ADMIN` | `204`, `401`, `403`, `404` |
| `POST` | `/api/v1/fincas` | `ADMIN`, `MEMBER` | `201`, `400`, `401`, `403`, `409` |
| `GET` | `/api/v1/fincas` | `ADMIN`, `MEMBER`, `REVIEWER` | `200`, `401` |
| `GET` | `/api/v1/fincas/{finca_id}` | `ADMIN`, `MEMBER`, `REVIEWER` | `200`, `401`, `404` |
| `PUT` | `/api/v1/fincas/{finca_id}` | `ADMIN`, `MEMBER` | `200`, `400`, `401`, `403`, `404` |
| `DELETE` | `/api/v1/fincas/{finca_id}` | `ADMIN` | `204`, `401`, `403`, `404` |

### Códigos de error uniformes (`ApiErrorResponse`)

| Código | Significado en la API |
|---|---|
| `400` | Datos de entrada inválidos o incumplimiento de reglas de dominio. |
| `401` | Encabezado `Authorization: Bearer` ausente/inválido, token expirado o credenciales incorrectas. |
| `403` | Usuario autenticado cuyo rol (`MEMBER` o `REVIEWER`) no tiene permisos para la operación. |
| `404` | El usuario o la finca solicitada no existe. |
| `409` | Conflicto de unicidad (correo electrónico o identificador de finca ya registrado). |

---

## Swagger / OpenAPI y Colección Postman

- **Swagger UI**: `/docs/swagger` (`http://localhost:8000/docs/swagger` o `https://backend-desarrollo-web-litestar.onrender.com/docs/swagger`)
- **Esquema OpenAPI JSON**: `/docs/openapi.json`
- **Colección Postman v2.1**: [`postman/fincas-litestar.postman_collection.json`](postman/fincas-litestar.postman_collection.json)
- **Guía de arquitectura y sustentación**: [`docs/GUIA_SUSTENTACION.md`](docs/GUIA_SUSTENTACION.md)

### Variables de la colección Postman

| Variable | Valor por defecto | Uso |
|---|---|---|
| `base_url` | `https://backend-desarrollo-web-litestar.onrender.com` | URL base del entorno; cámbiela a `http://localhost:8000` para pruebas locales |
| `login_email` | `""` | Correo configurado localmente antes de ejecutar Login (no confirmar en Git) |
| `login_password` | `""` | Contraseña configurada localmente antes de ejecutar Login (no confirmar en Git) |
| `token` | `""` | Token JWT actualizado automáticamente por el script de prueba de `POST /api/v1/auth/login` |
| `user_id` | `""` | UUID guardado automáticamente al ejecutar `POST /api/v1/users` |
| `finca_id` | `""` | UUID guardado automáticamente al ejecutar `POST /api/v1/fincas` |

**Orden sugerido de ejecución en Postman**: configure `base_url`, `login_email` y `login_password` → ejecute **Health y OpenAPI** → ejecute **Iniciar sesión** → ejecute las carpetas **Usuarios**, **Fincas - Ejercicio N.º 4** y **Pruebas RBAC (401 y 403)**.

---

## Despliegue en la Nube (Neon PostgreSQL + Render)

El proyecto incluye [`Dockerfile`](Dockerfile), [`render.yaml`](render.yaml) y [`Procfile`](Procfile) listos para despliegue en Render conectado a Neon PostgreSQL.

1. **Crear la base de datos en Neon**:
   - Obtenga la cadena de conexión con SSL requerido usando el formato:
     `postgresql://<USUARIO>:<CONTRASEÑA>@<TU_HOST_NEON>/<BASE_DE_DATOS>?sslmode=require`
   - `AppSettings` normaliza automáticamente `postgres://` o `postgresql://` a `postgresql+asyncpg://`, y el motor adapta `sslmode=require` para `asyncpg` con `pool_pre_ping=True`.

2. **Desplegar el servicio web en Render (`render.yaml` / `Dockerfile`)**:
   - Cree un Blueprint o Web Service Docker apuntando a la rama `main` con sonda `healthCheckPath: /health`.
   - `render.yaml` fija `APP_ENV=production`, `JWT_ALGORITHM=HS256`, `JWT_EXPIRATION_SECONDS=900`, `CORS_ORIGINS=["*"]` y autogenera `JWT_SECRET` (`generateValue: true`). Render inyecta `PORT`, soportado automáticamente por `APP_PORT`/`PORT`.
   - Configure manualmente en el panel de Render la variable secreta `DATABASE_URL` (`sync: false`) con su cadena de conexión de Neon.

3. **Sembrar el usuario administrador en la base de datos en la nube** (sin exponer credenciales en el repositorio):

   ```bash
   DATABASE_URL="postgresql+asyncpg://<USUARIO>:<CONTRASEÑA>@<TU_HOST_NEON>/<BASE_DE_DATOS>?sslmode=require" \
   JWT_SECRET="<SECRETO_JWT_MIN_32_CHARS>" \
   ADMIN_NAME="Administrador" \
   ADMIN_EMAIL="<ADMIN_EMAIL>" \
   ADMIN_PASSWORD="<ADMIN_PASSWORD>" \
   uv run fincas-seed-admin
   ```

4. **Comprobar el despliegue**: verifique `GET https://backend-desarrollo-web-litestar.onrender.com/health` (`200 OK`) y `GET https://backend-desarrollo-web-litestar.onrender.com/docs/swagger`.

---

## Pruebas y verificación de calidad

```bash
uv run pytest -v
uv run ruff check src tests
uv run ruff format --check src tests
```
