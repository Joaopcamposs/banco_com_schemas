"""Módulo de modelos ORM do SQLAlchemy.

Define as tabelas do banco de dados utilizando SQLAlchemy ORM:
- User: Usuário dentro do schema do tenant.
- PublicUser: Usuário na tabela pública (para autenticação cross-tenant).
- Company: Empresa/tenant do sistema.
"""

from __future__ import annotations

from uuid_utils import uuid7

from sqlalchemy import UUID, ForeignKey, String, LargeBinary, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class User(Base):
    """Modelo ORM representando um usuário dentro do schema de um tenant.

    Armazena informações do usuário específicas de cada empresa,
    incluindo e-mail e senha hasheada.
    """

    __tablename__ = "user"

    id: Mapped[UUID] = mapped_column(UUID, primary_key=True, unique=True, default=uuid7)
    company_id: Mapped[UUID] = mapped_column(ForeignKey("company.id"), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped["Company"] = relationship(
        "Company",
        back_populates="users",
        foreign_keys=[company_id],
    )


class PublicUser(Base):
    """Modelo ORM representando um usuário na tabela pública.

    Utilizado para autenticação cross-tenant. Armazena o hash e a versão
    criptografada do e-mail, além do hash da senha, permitindo identificar
    o tenant do usuário durante o login.
    """

    __tablename__ = "public_users"
    __table_args__ = (
        Index("ix_public_users_email_enc_company", "email_enc", "company_id"),
        {"schema": "public"},
    )

    id: Mapped[UUID] = mapped_column(UUID, primary_key=True, unique=True, default=uuid7)
    email_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    email_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    company_id: Mapped[UUID] = mapped_column(UUID, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)


class Company(Base):
    """Modelo ORM representando uma empresa/tenant do sistema.

    Cada empresa possui seu próprio schema no PostgreSQL, garantindo
    isolamento completo dos dados entre tenants.
    """

    __tablename__ = "company"

    id: Mapped[UUID] = mapped_column(UUID, primary_key=True, unique=True, default=uuid7)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    users: Mapped[list["User"]] = relationship(
        "User",
        back_populates="company",
        foreign_keys=[User.company_id],
    )
