"""Adaptadores de seguridad, middleware JWT y guards RBAC."""

from fincas_backend.infrastructure.security.auth_middleware import (
    JwtAuthenticationMiddleware,
    require_admin,
    require_admin_or_member,
    require_admin_or_reviewer,
    require_authenticated,
    require_roles,
)
from fincas_backend.infrastructure.security.jwt_service import JwtTokenProviderAdapter
from fincas_backend.infrastructure.security.password_hasher import BcryptPasswordHasherAdapter

__all__ = [
    "BcryptPasswordHasherAdapter",
    "JwtAuthenticationMiddleware",
    "JwtTokenProviderAdapter",
    "require_admin",
    "require_admin_or_member",
    "require_admin_or_reviewer",
    "require_authenticated",
    "require_roles",
]
