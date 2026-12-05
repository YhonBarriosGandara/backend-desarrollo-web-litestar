"""Entidades ORM de SQLAlchemy para las tablas de usuarios y fincas en PostgreSQL."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Numeric, String, false, func
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utc_now() -> datetime:
    """Devolver la marca temporal actual con zona horaria UTC."""
    return datetime.now(UTC)


class Base(AsyncAttrs, DeclarativeBase):
    """Clase base declarativa con soporte asíncrono para entidades ORM."""


class UserEntity(Base):
    """Entidad ORM correspondiente a la tabla `users`."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('ADMIN', 'MEMBER', 'REVIEWER')", name="ck_users_role"),
        CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE', 'PENDING', 'BLOCKED')",
            name="ck_users_status",
        ),
        Index("idx_users_role", "role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
    )


class FincaEntity(Base):
    """Entidad ORM correspondiente a la tabla `fincas`."""

    __tablename__ = "fincas"
    __table_args__ = (
        CheckConstraint("num_hectareas > 0", name="ck_fincas_num_hectareas_positive"),
        CheckConstraint("metros_cuadrados > 0", name="ck_fincas_metros_cuadrados_positive"),
        Index("idx_fincas_ciudad", "ciudad"),
        Index("idx_fincas_departamento", "departamento"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    num_hectareas: Mapped[Decimal] = mapped_column(
        Numeric(12, 2, asdecimal=True),
        nullable=False,
    )
    metros_cuadrados: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True),
        nullable=False,
    )
    propietario: Mapped[str] = mapped_column(String(100), nullable=False)
    capataz: Mapped[str] = mapped_column(String(100), nullable=False)
    pais: Mapped[str] = mapped_column(
        String(60),
        nullable=False,
        default="Colombia",
        server_default="Colombia",
    )
    departamento: Mapped[str] = mapped_column(String(60), nullable=False)
    ciudad: Mapped[str] = mapped_column(String(60), nullable=False)
    produce_leche: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    produce_cereales: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    produce_frutas: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    produce_verduras: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
    )
