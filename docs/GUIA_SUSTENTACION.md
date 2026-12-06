# Guía de Repaso y Sustentación — Backend Fincas & Users API (Litestar)

Documento de estudio y referencia rápida para explicar la arquitectura hexagonal, ejecutar pruebas locales o en la nube y verificar todos los requisitos del **Examen Final de Desarrollo Web (Grupo A1, Universidad de Cartagena - CTEV — Ejercicio N.º 4: Fincas y Usuarios)**.

> [!IMPORTANT]
> **Regla de seguridad de la asignatura:** este repositorio es público. Por instrucción del examen, las credenciales del administrador de prueba nunca se guardan en Git, `README.md`, `sql/`, la colección Postman ni en esta guía; van únicamente en el PDF privado entregado en Moodle SIMA-PESAD y tampoco deben mostrarse en el video.

---

## 1. Enlaces del sistema en producción

| Recurso | URL |
|---|---|
| **Backend desplegado (Render)** | `https://backend-desarrollo-web-litestar.onrender.com` |
| **Swagger UI** | `https://backend-desarrollo-web-litestar.onrender.com/docs/swagger` |
| **Esquema OpenAPI JSON** | `https://backend-desarrollo-web-litestar.onrender.com/docs/openapi.json` |
| **Sonda de salud** | `https://backend-desarrollo-web-litestar.onrender.com/health` y `/api/v1/health` |
| **Repositorio GitHub** | `https://github.com/YhonBarriosGandara/backend-desarrollo-web-litestar` |
| **Colección Postman v2.1** | [`postman/fincas-litestar.postman_collection.json`](../postman/fincas-litestar.postman_collection.json) |

---

## 2. Arquitectura Hexagonal y dirección de dependencias

El sistema implementa **Arquitectura Hexagonal (Puertos y Adaptadores)** sobre Python 3.12+ y Litestar. La regla clave es que **todas las dependencias apuntan hacia el centro**:

- `infrastructure/` depende de `application/` y `domain/`.
- `application/` depende únicamente de `domain/` y `common/`.
- `domain/` **no importa ningún framework** (ni Litestar, Pydantic, SQLAlchemy, PyJWT ni bcrypt).

```mermaid
flowchart LR
    Cliente["Cliente HTTP (Swagger / Postman)"]
    Middleware["JwtAuthenticationMiddleware + Guards RBAC"]
    Controllers["Controladores REST v1 + DTOs Pydantic + Mappers"]
    Inbound["Puertos de Entrada (*UseCase)"]
    Services["Servicios de Aplicación (*Service)"]
    Domain["Dominio: Modelos, Value Objects, Excepciones y Reglas"]
    Outbound["Puertos de Salida (*RepositoryPort, PasswordHasherPort, TokenProviderPort)"]
    Adapters["Adaptadores: PostgresUserAdapter, PostgresFincaAdapter, JwtTokenProviderAdapter, BcryptPasswordHasherAdapter"]
    DB[("PostgreSQL (Neon / Docker)")]

    Cliente --> Middleware --> Controllers --> Inbound --> Services
    Services --> Domain
    Services --> Outbound
    Adapters -. implementa .-> Outbound
    Adapters --> DB
```

Esta separación se verifica de forma automática en las pruebas unitarias mediante análisis AST:
- `test_domain_layer_has_no_external_framework_imports` en [`tests/unit/domain/test_user_enums_and_exceptions.py`](../tests/unit/domain/test_user_enums_and_exceptions.py)
- `test_application_layer_has_no_external_framework_imports` en [`tests/unit/application/test_user_dtos.py`](../tests/unit/application/test_user_dtos.py)

---

## 3. Mapa de capas, clases y puertos

### 3.1 Dominio (`src/fincas_backend/domain/`)

Contiene el núcleo del negocio y los contratos abstractos hacia el exterior:

| Elemento | Clases principales | Ubicación |
|---|---|---|
| **Modelos inmutables** | `UserModel` (`create`, `from_primitives`, `activate`, `deactivate`, `block`, `is_active`, `update_profile`) y `FincaModel` (`create`, `from_primitives`, `update`) | [`models/user_model.py`](../src/fincas_backend/domain/models/user_model.py), [`models/finca_model.py`](../src/fincas_backend/domain/models/finca_model.py) |
| **Value Objects (Usuarios)** | `UserId` (UUID), `UserName`, `UserEmail`, `PlainPassword`, `HashedPassword` | [`value_objects/user_value_objects.py`](../src/fincas_backend/domain/value_objects/user_value_objects.py) |
| **Value Objects (Fincas)** | `FincaId`, `FincaNombre`, `FincaSuperficie`, `FincaPersonal`, `FincaUbicacion`, `FincaProduccion` | [`value_objects/finca_value_objects.py`](../src/fincas_backend/domain/value_objects/finca_value_objects.py) |
| **Reglas del caso (Finca)** | `num_hectareas > 0`, cálculo/validación de `metros_cuadrados = num_hectareas * 10000`, `pais = "Colombia"` por defecto, 4 booleanos estrictos de producción | [`constants/finca_constants.py`](../src/fincas_backend/domain/constants/finca_constants.py), [`value_objects/finca_value_objects.py`](../src/fincas_backend/domain/value_objects/finca_value_objects.py) |
| **Enums y constantes (Usuario)** | `UserRole` (`ADMIN`, `REVIEWER`, `MEMBER`), `UserStatus` (`PENDING`, `ACTIVE`, `INACTIVE`, `BLOCKED`), `USER_PASSWORD_MIN_LENGTH = 8` | [`enums/user_enums.py`](../src/fincas_backend/domain/enums/user_enums.py), [`constants/user_constants.py`](../src/fincas_backend/domain/constants/user_constants.py) |
| **Excepciones** | `DomainException`, `FincaNotFoundException`, `FincaAlreadyExistsException`, `InvalidFincaDataException`, `UserNotFoundException`, `UserAlreadyExistsException`, `InvalidCredentialsException` | [`exceptions/`](../src/fincas_backend/domain/exceptions/) |
| **Puertos de salida (`Protocol`)** | `FincaRepositoryPort`, `UserRepositoryPort`, `PasswordHasherPort`, `TokenProviderPort` (más `IssuedToken` y `TokenPayload`) | [`ports/outbound/finca_ports.py`](../src/fincas_backend/domain/ports/outbound/finca_ports.py), [`ports/outbound/user_ports.py`](../src/fincas_backend/domain/ports/outbound/user_ports.py) |

### 3.2 Aplicación (`src/fincas_backend/application/`)

Orquesta los casos de uso comunicando las entradas con el dominio y los puertos de salida:

| Elemento | Clases principales | Ubicación |
|---|---|---|
| **Puertos de entrada (`Protocol`) — Usuarios** | `LoginUseCase`, `RegisterUserUseCase`, `CreateUserUseCase`, `GetUserByIdUseCase`, `ListUsersUseCase`, `UpdateUserUseCase`, `DeleteUserUseCase` | [`ports/inbound/user_use_cases.py`](../src/fincas_backend/application/ports/inbound/user_use_cases.py) |
| **Puertos de entrada (`Protocol`) — Fincas** | `CreateFincaUseCase`, `GetFincaByIdUseCase`, `ListFincasUseCase`, `UpdateFincaUseCase`, `DeleteFincaUseCase` | [`ports/inbound/finca_use_cases.py`](../src/fincas_backend/application/ports/inbound/finca_use_cases.py) |
| **Servicios (Usuarios y Auth)** | `LoginService` (verifica hash + estado `ACTIVE` + emite JWT), `GetUserByIdService`, `ListUsersService`, `RegisterUserService` (fuerza `MEMBER` y `ACTIVE`), `CreateUserService`, `UpdateUserService` (conserva contraseña si viene `None`), `DeleteUserService` | [`services/user_auth_query_services.py`](../src/fincas_backend/application/services/user_auth_query_services.py), [`services/user_write_services.py`](../src/fincas_backend/application/services/user_write_services.py) |
| **Servicios (Fincas)** | `CreateFincaService`, `GetFincaByIdService`, `ListFincasService`, `UpdateFincaService`, `DeleteFincaService` | [`services/finca_services.py`](../src/fincas_backend/application/services/finca_services.py) |
| **DTOs internos y Mappers** | `command/`, `queries/`, `request/`, `response/`, `UserApplicationMapper`, `FincaApplicationMapper` | [`dto/`](../src/fincas_backend/application/dto/), [`mappers/`](../src/fincas_backend/application/mappers/) |

### 3.3 Infraestructura (`src/fincas_backend/infrastructure/`)

Implementa los adaptadores concretos de HTTP, seguridad, persistencia y configuración:

| Elemento | Clases / componentes | Ubicación |
|---|---|---|
| **EntryPoints (Controladores REST v1)** | `HealthController` + `root_health`, `AuthController`, `UserController`, `FincaController` | [`entrypoints/rest/v1/controllers/`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/controllers/) |
| **DTOs REST, Mappers y Errores** | `RegisterRestRequest`, `LoginRestRequest`, `CreateUserRestRequest`, `UpdateUserRestRequest`, `CreateFincaRestRequest`, `UpdateFincaRestRequest`, `UserRestResponse`, `AuthTokenRestResponse`, `FincaRestResponse`, `ApiErrorResponse`, `AuthUserRestMapper`, `FincaRestMapper`, `build_exception_handlers` | [`entrypoints/rest/v1/dto/`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/dto/), [`mappers/rest_mappers.py`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/mappers/rest_mappers.py), [`exception_handlers.py`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/exception_handlers.py) |
| **Autenticación JWT y RBAC** | `JwtAuthenticationMiddleware`, `require_roles` (`require_admin`, `require_admin_or_reviewer`, `require_admin_or_member`, `require_authenticated`), `JwtTokenProviderAdapter`, `BcryptPasswordHasherAdapter` | [`security/auth_middleware.py`](../src/fincas_backend/infrastructure/security/auth_middleware.py), [`security/jwt_service.py`](../src/fincas_backend/infrastructure/security/jwt_service.py), [`security/password_hasher.py`](../src/fincas_backend/infrastructure/security/password_hasher.py) |
| **Persistencia PostgreSQL** | `PostgresUserAdapter`, `PostgresFincaAdapter`, `UserEntity`, `FincaEntity`, `UserPersistenceMapper`, `FincaPersistenceMapper`, `prepare_async_database_config`, `create_db_engine`, `init_schema` | [`adapters/outbound/persistence/postgres/`](../src/fincas_backend/infrastructure/adapters/outbound/persistence/postgres/) |
| **Configuración, DI y Arranque** | `AppSettings` (normaliza `postgres://`/`postgresql://` a `postgresql+asyncpg://`, soporta `PORT`), `AppContainer` + `build_container`, `create_app`, `seed_admin_user` | [`config/settings.py`](../src/fincas_backend/infrastructure/config/settings.py), [`config/container.py`](../src/fincas_backend/infrastructure/config/container.py), [`config/seed_admin.py`](../src/fincas_backend/infrastructure/config/seed_admin.py), [`main.py`](../src/fincas_backend/main.py) |

---

## 4. Trazado paso a paso para explicar en el video (`POST /api/v1/fincas`)

Este es el recorrido exacto que pide la guía desde el controlador hasta la base de datos:

```mermaid
sequenceDiagram
    participant C as Cliente HTTP
    participant M as JwtAuthenticationMiddleware
    participant G as Guard require_admin_or_member
    participant Ctrl as FincaController.create_finca
    participant UC as CreateFincaService (CreateFincaUseCase)
    participant Dom as FincaModel / FincaSuperficie
    participant Repo as PostgresFincaAdapter (FincaRepositoryPort)
    participant DB as Neon PostgreSQL

    C->>M: POST /api/v1/fincas + Bearer JWT + JSON
    M->>M: JwtTokenProviderAdapter.verify_access_token(token)
    M->>G: Adjunta TokenPayload en connection.user
    G->>Ctrl: Valida rol ADMIN o MEMBER (si no, HTTP 403)
    Ctrl->>UC: Mapea CreateFincaRestRequest -> CreateFincaCommand
    UC->>Dom: FincaApplicationMapper -> valida reglas y calcula metros_cuadrados
    UC->>Repo: get_by_id(id) y save(FincaModel)
    Repo->>DB: SELECT + INSERT en tabla fincas
    DB-->>Repo: Fila persistida
    Repo-->>UC: FincaModel reconstruido
    UC-->>Ctrl: FincaResponse
    Ctrl-->>C: HTTP 201 Created (FincaRestResponse)
```

### Puntos clave para señalar en pantalla durante el video

1. **Dónde se valida el JWT:**
   - Registro del middleware en [`main.py`](../src/fincas_backend/main.py) (excluye `/health`, `/api/v1/health`, `/docs` y `/api/v1/auth/`).
   - Validación de cabecera `Authorization: Bearer <token>` en `JwtAuthenticationMiddleware.authenticate_request` ([`auth_middleware.py`](../src/fincas_backend/infrastructure/security/auth_middleware.py)).
   - Firma y expiración (`sub`, `email`, `role`, `iat`, `exp`) en `JwtTokenProviderAdapter.verify_access_token` ([`jwt_service.py`](../src/fincas_backend/infrastructure/security/jwt_service.py)).
   - *Nota sobre expiración:* el token dura exactamente `JWT_EXPIRATION_SECONDS` segundos; no se renueva solo al expirar (devuelve `401` y requiere un nuevo `POST /api/v1/auth/login`).
2. **Dónde se aplican los permisos (RBAC):**
   - Definición de guards `require_roles`, `require_admin`, `require_admin_or_reviewer`, `require_admin_or_member`, `require_authenticated` en [`auth_middleware.py`](../src/fincas_backend/infrastructure/security/auth_middleware.py).
   - Uso en cada endpoint mediante `guards=[...]` en [`user_controller.py`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/controllers/user_controller.py) y [`finca_controller.py`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/controllers/finca_controller.py).
3. **Dónde están las reglas del caso:**
   - Conversión `metros_cuadrados = num_hectareas * 10000`, validación `num_hectareas > 0` y país `"Colombia"` por defecto en [`finca_value_objects.py`](../src/fincas_backend/domain/value_objects/finca_value_objects.py) (`FincaSuperficie`, `FincaUbicacion`).
   - Registro público forzado a `MEMBER` + `ACTIVE`, verificación de estado activo en login y preservación de contraseña en actualizaciones en [`user_write_services.py`](../src/fincas_backend/application/services/user_write_services.py) y [`user_auth_query_services.py`](../src/fincas_backend/application/services/user_auth_query_services.py).
4. **Dónde se manejan los errores uniformes:**
   - `build_exception_handlers` en [`exception_handlers.py`](../src/fincas_backend/infrastructure/entrypoints/rest/v1/exception_handlers.py) traduce excepciones de dominio a `400`, `401`, `403`, `404` (`FincaNotFoundException`, `UserNotFoundException`) y `409` (`FincaAlreadyExistsException`, `UserAlreadyExistsException`).

---

## 5. Matriz de endpoints y permisos RBAC

| Recurso / Método | Ruta | Quién puede | Qué responde si no tiene permiso |
|---|---|---|---|
| `GET` | `/health` y `/api/v1/health` | Pública (`noauth`) | `200` |
| `GET` | `/docs/swagger` y `/docs/openapi.json` | Pública (`noauth`) | `200` |
| `POST` | `/api/v1/auth/register` | Pública (crea `MEMBER` `ACTIVE`) | `201` / `400` / `409` |
| `POST` | `/api/v1/auth/login` | Pública (devuelve JWT Bearer) | `200` / `401` |
| `GET` | `/api/v1/users` y `/api/v1/users/{user_id}` | `ADMIN`, `REVIEWER` | `401` sin token · `403` si es `MEMBER` |
| `POST` / `PUT` / `DELETE` | `/api/v1/users` y `/api/v1/users/{user_id}` | Solo `ADMIN` | `401` sin token · `403` si es `MEMBER` o `REVIEWER` |
| `GET` | `/api/v1/fincas` y `/api/v1/fincas/{finca_id}` | `ADMIN`, `MEMBER`, `REVIEWER` | `401` sin token |
| `POST` / `PUT` | `/api/v1/fincas` y `/api/v1/fincas/{finca_id}` | `ADMIN`, `MEMBER` | `401` sin token · `403` si es `REVIEWER` |
| `DELETE` | `/api/v1/fincas/{finca_id}` | Solo `ADMIN` | `401` sin token · `403` si es `MEMBER` o `REVIEWER` |

---

## 6. Comandos para levantar y probar en entorno local

### 6.1 Levantar la API localmente con PostgreSQL en Docker

```bash
# 1. Instalar dependencias (si es la primera vez)
uv sync

# 2. Levantar PostgreSQL 16 local (ejecuta sql/01_schema.sql y sql/02_seed_fincas.sql al crear el volumen)
docker compose up -d postgres

# 3. Configurar .env local (editar JWT_SECRET con al menos 32 caracteres)
cp .env.example .env

# 4. Crear usuario administrador inicial (valores solo por entorno)
ADMIN_NAME="Administrador" \
ADMIN_EMAIL="<ADMIN_EMAIL>" \
ADMIN_PASSWORD="<ADMIN_PASSWORD>" \
uv run fincas-seed-admin

# 5. Iniciar servidor local con recarga automática
uv run uvicorn fincas_backend.main:create_app --factory --reload
```

URLs locales al arrancar:
- Sonda de salud: `http://localhost:8000/health`
- Swagger UI: `http://localhost:8000/docs/swagger`
- OpenAPI JSON: `http://localhost:8000/docs/openapi.json`

### 6.2 Levantar todo el stack local en contenedores (PostgreSQL + API)

```bash
docker compose up --build
```

### 6.3 Verificar pruebas, arquitectura y calidad de código

```bash
uv run pytest -v
uv run ruff check src tests
uv run ruff format --check src tests
```

---

## 7. Checklist completo de entrega (Guía del docente)

### 7.1 Video de sustentación (50 % — cada condición faltante califica `0.0`)

- [ ] Duración **mínima de 10 minutos**.
- [ ] **Cámara encendida** durante toda la grabación y explicación con tu propia voz.
- [ ] Presentación al inicio: nombre completo, grupo (`A1`), ejercicio asignado (**N.º 4: Fincas y Usuarios**) y framework (**Litestar** en Python).
- [ ] Demostración en vivo contra **`https://backend-desarrollo-web-litestar.onrender.com`** (Swagger UI y/o Postman):
  - [ ] Iniciar sesión en `POST /api/v1/auth/login` y autenticar peticiones con `Authorization: Bearer <token>`.
  - [ ] CRUD completo de **Usuarios** (`POST`, `GET` listado, `GET` por ID, `PUT`, `DELETE`).
  - [ ] CRUD completo de **Fincas** (`POST` mostrando el cálculo de `metros_cuadrados`, `GET` listado, `GET` por ID, `PUT`, `DELETE`).
  - [ ] Mostrar **una operación permitida** (`200`/`201`) y **una operación rechazada por falta de permisos (`403`)** (por ejemplo, `DELETE /api/v1/fincas/{id}` o `GET /api/v1/users` usando el usuario `MEMBER`).
  - [ ] Verificar que **no se muestre la contraseña del usuario administrador** en pantalla durante el video.
- [ ] Explicación del código fuente en el editor:
  - [ ] Trazar una operación desde el controlador hasta el caso de uso y el adaptador de persistencia.
  - [ ] Mostrar dónde se valida el JWT (`JwtAuthenticationMiddleware` + `JwtTokenProviderAdapter`).
  - [ ] Mostrar dónde se aplican los permisos RBAC (`guards` en controladores + `require_roles`).
  - [ ] Mostrar dónde viven las reglas del caso (`domain/value_objects/` y `domain/models/`).
- [ ] Subir el video únicamente a **YouTube** o **Google Drive desde la cuenta institucional**, con acceso abierto para el docente.

### 7.2 Documento PDF en Moodle SIMA-PESAD (1 sola página)

- [ ] Un **único archivo PDF de una sola página** dentro del plazo publicado.
- [ ] Universidad, carrera, semestre, asignatura (`Desarrollo Web`) y grupo (`A1`).
- [ ] Código y nombre completo del estudiante.
- [ ] Enlace al video de sustentación (verificado en ventana privada/incógnito).
- [ ] Enlace directo al repositorio GitHub del backend: `https://github.com/YhonBarriosGandara/backend-desarrollo-web-litestar`.
- [ ] URL del backend desplegado: `https://backend-desarrollo-web-litestar.onrender.com`.
- [ ] Usuario/correo y contraseña del administrador de prueba registrado previamente (solo en este PDF).
- [ ] Enlaces de pruebas (opción Postman + Swagger):
  - [ ] Swagger UI: `https://backend-desarrollo-web-litestar.onrender.com/docs/swagger`
  - [ ] OpenAPI JSON: `https://backend-desarrollo-web-litestar.onrender.com/docs/openapi.json`
  - [ ] Colección Postman en el repositorio: `https://github.com/YhonBarriosGandara/backend-desarrollo-web-litestar/blob/main/postman/fincas-litestar.postman_collection.json`
