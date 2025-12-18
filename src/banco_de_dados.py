from __future__ import annotations

import os
from contextlib import asynccontextmanager
from uuid import uuid4, UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from src.constantes import (
    DB_HOST,
    DB_PASSWORD,
    DB_USER,
    DB_NAME,
    EMAIL_PRIMEIRO_USUARIO,
    SENHA_PRIMEIRO_USUARIO,
)


def obter_uri_do_banco_de_dados(eh_teste: bool = False) -> str:
    ambiente_de_teste = eh_teste or os.getenv("TEST_ENV")
    em_docker = os.getenv("IN_DOCKER", "false").lower() == "true"

    host = DB_HOST
    port = 5432 if any([ambiente_de_teste, em_docker]) else 5439
    password = DB_PASSWORD
    user = DB_USER
    db_name = DB_NAME
    database_uri = f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db_name}"

    return database_uri


# ---------- Database setup ----------
DATABASE_URL = obter_uri_do_banco_de_dados()
engine = create_async_engine(DATABASE_URL, future=True)
SessionLocal = async_sessionmaker(
    bind=engine, autoflush=False, autocommit=False, class_=AsyncSession
)
Base = declarative_base()


# ---------- Context managers ----------
@asynccontextmanager
async def get_db_session():
    async with SessionLocal() as db:
        try:
            yield db
        finally:
            await db.close()


@asynccontextmanager
async def get_tenant_session(schema_id: str):
    async with get_db_session() as db:
        # switch search_path to tenant schema
        await db.execute(text(f'SET search_path TO "{schema_id}"'))
        yield db


async def create_tenant_schema(schema_id: str):
    """
    1. Cria o schema no Postgres
    2. Ajusta os metadados para usar schema_id
    3. Cria as tabelas do tenant dentro dele
    4. Restaura schema=None nos metadados
    """
    # 1) criar schema
    async with engine.begin() as conn:
        await conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema_id}"'))

    # 2) atribuir schema nos objetos
    for table in Base.metadata.sorted_tables:
        if table.schema != "public":
            table.schema = schema_id

    # 3) criar tabelas no novo schema
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # 4) restaurar esquema padrão (public)
    for table in Base.metadata.sorted_tables:
        if table.schema != "public":
            table.schema = None


SCHEMAS_PARA_NAO_LISTAR: tuple[str, ...] = (
    "public",
    "information_schema",
    "pg_catalog",
    "pg_toast",
)


async def listar_schemas_existentes() -> list[str]:
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT schema_name FROM information_schema.schemata")
        )
        return [row[0] for row in result if row[0] not in SCHEMAS_PARA_NAO_LISTAR]


async def verificar_schema_existente(schema_id: str) -> None:
    """
    Verifica se o schema existe no banco de dados.
    :param schema_id: ID do schema a ser verificado.
    :return: True se o schema existir, False caso contrário.
    """
    async with engine.begin() as conn:
        result = await conn.execute(
            text(
                f"SELECT schema_name FROM information_schema.schemata WHERE schema_name = '{schema_id}'"
            )
        )
        if result.fetchone():
            raise ValueError(f"Schema {schema_id} já existe")


async def criar_primeira_empresa_e_usuario():
    schemas = await listar_schemas_existentes()
    # verificar se algum schema é um uuid valido
    for schema in schemas:
        try:
            UUID(schema)
            return
        except ValueError:
            pass

    # gerar uuid
    id_empresa = uuid4()

    # verificar se ha schema com esse uuid
    await verificar_schema_existente(str(id_empresa))

    # criar schema
    await create_tenant_schema(str(id_empresa))

    # criar empresa
    from src.repositorios import CompanyRepository, UserRepository

    await CompanyRepository().create("Empresa 1", id_empresa)

    # criar usuario
    await UserRepository().create(
        EMAIL_PRIMEIRO_USUARIO, SENHA_PRIMEIRO_USUARIO, id_empresa
    )
