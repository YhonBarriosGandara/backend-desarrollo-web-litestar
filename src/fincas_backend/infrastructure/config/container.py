"""Contenedor de inyección de dependencias para adaptadores y casos de uso."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from fincas_backend.application.ports.inbound import (
    CreateFincaUseCase,
    CreateUserUseCase,
    DeleteFincaUseCase,
    DeleteUserUseCase,
    GetFincaByIdUseCase,
    GetUserByIdUseCase,
    ListFincasUseCase,
    ListUsersUseCase,
    LoginUseCase,
    RegisterUserUseCase,
    UpdateFincaUseCase,
    UpdateUserUseCase,
)
from fincas_backend.application.services import (
    CreateFincaService,
    CreateUserService,
    DeleteFincaService,
    DeleteUserService,
    GetFincaByIdService,
    GetUserByIdService,
    ListFincasService,
    ListUsersService,
    LoginService,
    RegisterUserService,
    UpdateFincaService,
    UpdateUserService,
)
from fincas_backend.domain.ports.outbound import (
    FincaRepositoryPort,
    PasswordHasherPort,
    TokenProviderPort,
    UserRepositoryPort,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.adapters import (
    PostgresFincaAdapter,
    PostgresUserAdapter,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.config import (
    create_db_engine,
    create_session_factory,
)
from fincas_backend.infrastructure.config.settings import AppSettings
from fincas_backend.infrastructure.security import (
    BcryptPasswordHasherAdapter,
    JwtTokenProviderAdapter,
)


@dataclass(frozen=True, slots=True)
class AppContainer:
    """Agrupa la configuración, adaptadores de salida y casos de uso de la aplicación."""

    settings: AppSettings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    password_hasher: PasswordHasherPort
    token_provider: TokenProviderPort
    user_repository: UserRepositoryPort
    finca_repository: FincaRepositoryPort
    login_use_case: LoginUseCase
    register_user_use_case: RegisterUserUseCase
    create_user_use_case: CreateUserUseCase
    get_user_by_id_use_case: GetUserByIdUseCase
    list_users_use_case: ListUsersUseCase
    update_user_use_case: UpdateUserUseCase
    delete_user_use_case: DeleteUserUseCase
    create_finca_use_case: CreateFincaUseCase
    get_finca_by_id_use_case: GetFincaByIdUseCase
    list_fincas_use_case: ListFincasUseCase
    update_finca_use_case: UpdateFincaUseCase
    delete_finca_use_case: DeleteFincaUseCase


def build_container(settings: AppSettings) -> AppContainer:
    """Construir y cablear los adaptadores reales y servicios de aplicación."""
    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    password_hasher = BcryptPasswordHasherAdapter()
    token_provider = JwtTokenProviderAdapter(
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expiration_seconds=settings.jwt_expiration_seconds,
    )
    user_repository = PostgresUserAdapter(session_factory)
    finca_repository = PostgresFincaAdapter(session_factory)

    return AppContainer(
        settings=settings,
        engine=engine,
        session_factory=session_factory,
        password_hasher=password_hasher,
        token_provider=token_provider,
        user_repository=user_repository,
        finca_repository=finca_repository,
        login_use_case=LoginService(
            user_repository=user_repository,
            password_hasher=password_hasher,
            token_provider=token_provider,
        ),
        register_user_use_case=RegisterUserService(
            user_repository=user_repository,
            password_hasher=password_hasher,
        ),
        create_user_use_case=CreateUserService(
            user_repository=user_repository,
            password_hasher=password_hasher,
        ),
        get_user_by_id_use_case=GetUserByIdService(user_repository=user_repository),
        list_users_use_case=ListUsersService(user_repository=user_repository),
        update_user_use_case=UpdateUserService(
            user_repository=user_repository,
            password_hasher=password_hasher,
        ),
        delete_user_use_case=DeleteUserService(user_repository=user_repository),
        create_finca_use_case=CreateFincaService(finca_repository=finca_repository),
        get_finca_by_id_use_case=GetFincaByIdService(finca_repository=finca_repository),
        list_fincas_use_case=ListFincasService(finca_repository=finca_repository),
        update_finca_use_case=UpdateFincaService(finca_repository=finca_repository),
        delete_finca_use_case=DeleteFincaService(finca_repository=finca_repository),
    )
