"""Módulo de configuração e gerenciamento do banco de dados.

Responsável pela conexão com o PostgreSQL, gerenciamento de sessões assíncronas,
criação e listagem de schemas para multi-tenancy, e inicialização da primeira
empresa e usuário do sistema.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from uuid import UUID

from uuid_utils import uuid7

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    AsyncEngine,
    async_sessionmaker,
)
from sqlalchemy.orm import declarative_base

from src.constants import (
    DB_HOST,
    DB_PASSWORD,
    DB_USER,
    DB_NAME,
    FIRST_USER_EMAIL,
    FIRST_USER_PASSWORD,
)


def get_database_uri(is_test: bool = False) -> str:
    """Constrói e retorna a URI de conexão com o banco de dados PostgreSQL.

    Args:
        is_test: Indica se o ambiente é de teste. Quando True, utiliza a porta padrão
                 do PostgreSQL (5432).

    Returns:
        String de conexão no formato asyncpg para o SQLAlchemy.
    """
    test_environment: bool = is_test or bool(os.getenv("TEST_ENV"))
    in_docker: bool = os.getenv("IN_DOCKER", "false").lower() == "true"

    host: str = DB_HOST
    port: int = 5432 if any([test_environment, in_docker]) else 5439
    password: str = DB_PASSWORD
    user: str = DB_USER
    db_name: str = DB_NAME
    database_uri: str = f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db_name}"

    return database_uri


# ---------- Database setup ----------
DATABASE_URL: str = get_database_uri()
engine: AsyncEngine = create_async_engine(DATABASE_URL, future=True)
SessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine, autoflush=False, autocommit=False, class_=AsyncSession
)
Base = declarative_base()


# ---------- Context managers ----------
@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Gerenciador de contexto assíncrono para obter uma sessão do banco de dados.

    Yields:
        Sessão assíncrona do SQLAlchemy para executar operações no banco.
    """
    async with SessionLocal() as db:
        try:
            yield db
        finally:
            await db.close()


@asynccontextmanager
async def get_tenant_session(
    schema_id: str,
) -> AsyncGenerator[AsyncSession, None]:
    """Gerenciador de contexto assíncrono para obter uma sessão com search_path de um tenant.

    Altera o search_path do PostgreSQL para o schema do tenant especificado,
    permitindo operações isoladas por empresa.

    Args:
        schema_id: Identificador do schema (UUID da empresa) a ser utilizado.

    Yields:
        Sessão assíncrona do SQLAlchemy configurada para o schema do tenant.
    """
    async with get_db_session() as db:
        await db.execute(text(f'SET search_path TO "{schema_id}"'))
        yield db


async def create_tenant_schema(schema_id: str) -> None:
    """Cria um novo schema de tenant no PostgreSQL e suas tabelas.

    Executa os seguintes passos:
    1. Cria o schema no PostgreSQL (se não existir).
    2. Ajusta os metadados do SQLAlchemy para usar o schema_id.
    3. Cria as tabelas do tenant dentro do novo schema.
    4. Restaura o schema padrão (None) nos metadados.

    Args:
        schema_id: Identificador único do schema (geralmente UUID da empresa).
    """
    async with engine.begin() as conn:
        await conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema_id}"'))

    for table in Base.metadata.sorted_tables:
        if table.schema != "public":
            table.schema = schema_id

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    for table in Base.metadata.sorted_tables:
        if table.schema != "public":
            table.schema = None


SCHEMAS_TO_EXCLUDE: tuple[str, ...] = (
    "public",
    "information_schema",
    "pg_catalog",
    "pg_toast",
)


async def list_existing_schemas() -> list[str]:
    """Lista todos os schemas existentes no banco de dados, excluindo os schemas do sistema.

    Returns:
        Lista de nomes de schemas que não fazem parte dos schemas internos do PostgreSQL.
    """
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT schema_name FROM information_schema.schemata")
        )
        return [row[0] for row in result if row[0] not in SCHEMAS_TO_EXCLUDE]


async def check_schema_exists(schema_id: str) -> None:
    """Verifica se um schema já existe no banco de dados e lança exceção se existir.

    Args:
        schema_id: Identificador do schema a ser verificado.

    Raises:
        ValueError: Se o schema já existir no banco de dados.
    """
    async with engine.begin() as conn:
        result = await conn.execute(
            text(
                f"SELECT schema_name FROM information_schema.schemata "
                f"WHERE schema_name = '{schema_id}'"
            )
        )
        if result.fetchone():
            raise ValueError(f"Schema {schema_id} already exists")


async def create_first_company_and_user() -> None:
    """Cria a primeira empresa e usuário do sistema na inicialização.

    Verifica se já existem schemas de tenant (UUIDs válidos) no banco.
    Se não houver nenhum, cria automaticamente a primeira empresa e o primeiro
    usuário administrador com as credenciais definidas nas variáveis de ambiente.
    """
    schemas: list[str] = await list_existing_schemas()
    for schema in schemas:
        try:
            UUID(schema)
            return
        except ValueError:
            pass

    company_id: UUID = uuid7()

    await check_schema_exists(str(company_id))

    await create_tenant_schema(str(company_id))

    from src.repositories import CompanyRepository, UserRepository

    await CompanyRepository().create("Company 1", company_id)

    await UserRepository().create(FIRST_USER_EMAIL, FIRST_USER_PASSWORD, company_id)
