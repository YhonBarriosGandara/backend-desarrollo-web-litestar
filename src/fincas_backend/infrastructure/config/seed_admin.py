"""Script CLI idempotente para crear el usuario administrador inicial desde entorno."""

import asyncio
import os

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.value_objects import PlainPassword, UserEmail, UserName
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.config import init_schema
from fincas_backend.infrastructure.config.container import AppContainer, build_container
from fincas_backend.infrastructure.config.settings import AppSettings


async def seed_admin_user(
    settings: AppSettings,
    *,
    name: str,
    email: str,
    password: str,
    container: AppContainer | None = None,
) -> bool:
    """Crear de forma idempotente el usuario administrador si aún no existe.

    Devuelve ``True`` si el administrador fue creado y ``False`` si ya estaba registrado.
    """
    owns_container = container is None
    active_container = container if container is not None else build_container(settings)
    try:
        await init_schema(active_container.engine)
        admin_email = UserEmail(email)
        existing = await active_container.user_repository.get_by_email(admin_email)
        if existing is not None:
            return False

        admin_user = UserModel.create(
            name=UserName(name),
            email=admin_email,
            password=active_container.password_hasher.hash(PlainPassword(password)),
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE,
        )
        await active_container.user_repository.save(admin_user)
        return True
    finally:
        if owns_container:
            await active_container.engine.dispose()


def main() -> None:
    """Leer credenciales desde variables de entorno y ejecutar el sembrado del administrador."""
    admin_name = os.environ.get("ADMIN_NAME", "").strip() or "Administrador"
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip()
    admin_password = os.environ.get("ADMIN_PASSWORD", "").strip()

    missing_vars = [
        env_name
        for env_name, env_value in (
            ("ADMIN_EMAIL", admin_email),
            ("ADMIN_PASSWORD", admin_password),
        )
        if not env_value
    ]
    if missing_vars:
        missing_list = ", ".join(missing_vars)
        raise SystemExit(
            f"Error: faltan variables de entorno obligatorias para sembrar el administrador: "
            f"{missing_list}."
        )

    settings = AppSettings()
    created = asyncio.run(
        seed_admin_user(
            settings,
            name=admin_name,
            email=admin_email,
            password=admin_password,
        )
    )
    if created:
        print("Usuario administrador creado correctamente.")
    else:
        print("El usuario administrador ya existe; no se realizaron cambios.")
