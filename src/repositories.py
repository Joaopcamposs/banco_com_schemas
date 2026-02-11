"""Módulo de repositórios para acesso ao banco de dados.

Implementa o padrão Repository para encapsular a lógica de acesso a dados,
fornecendo métodos CRUD para empresas e usuários, incluindo operações
em schemas de tenant e na tabela pública.
"""

from uuid import UUID

from uuid_utils import uuid7

from sqlalchemy import select

from src.database import (
    create_tenant_schema,
    get_tenant_session,
)
from src.utils import hash_email, decrypt_email, encrypt_email, hash_password
from src.models import User, Company, PublicUser


class CompanyRepository:
    """Repositório para operações de banco de dados relacionadas a empresas.

    Gerencia a criação de empresas com seus respectivos schemas de tenant
    e a listagem de empresas dentro de um schema específico.
    """

    async def list(self, schema_id: str) -> list[Company]:
        """Lista todas as empresas dentro de um schema de tenant.

        Args:
            schema_id: Identificador do schema (UUID da empresa) para consulta.

        Returns:
            Lista de objetos Company encontrados no schema.
        """
        async with get_tenant_session(schema_id) as db:
            result = await db.execute(select(Company))
            companies: list[Company] = list(result.scalars().all())
            return companies

    async def create(self, name: str, company_id: UUID | None = None) -> Company:
        """Cria uma nova empresa com seu próprio schema de tenant.

        Gera um UUID (se não fornecido), cria o schema no PostgreSQL,
        e insere o registro da empresa dentro do novo schema.

        Args:
            name: Nome da empresa a ser criada.
            company_id: UUID opcional para a empresa. Se não fornecido, será gerado.

        Returns:
            Objeto Company recém-criado com todos os campos preenchidos.
        """
        company_id = company_id or uuid7()

        await create_tenant_schema(str(company_id))
        async with get_tenant_session(str(company_id)) as db:
            company: Company = Company(name=name, id=company_id)
            db.add(company)
            await db.commit()
            await db.refresh(company)
            return company


class UserRepository:
    """Repositório para operações de banco de dados relacionadas a usuários.

    Gerencia a criação, listagem e busca de usuários tanto nos schemas
    de tenant quanto na tabela pública de autenticação.
    """

    async def list(self, company_id: UUID) -> list[User]:
        """Lista todos os usuários de uma empresa específica.

        Args:
            company_id: UUID da empresa cujos usuários serão listados.

        Returns:
            Lista de objetos User pertencentes à empresa.
        """
        async with get_tenant_session(str(company_id)) as db:
            result = await db.execute(select(User))
            users: list[User] = list(result.scalars().all())
            return users

    async def get_user_by_email_and_company_id(
        self, email: str, company_id: UUID
    ) -> User | None:
        """Busca um usuário pelo e-mail dentro do schema de uma empresa.

        Args:
            email: Endereço de e-mail do usuário.
            company_id: UUID da empresa onde buscar o usuário.

        Returns:
            Objeto User se encontrado, None caso contrário.
        """
        async with get_tenant_session(str(company_id)) as db:
            stmt = select(User).where(User.email == email)
            result = await db.execute(stmt)
            user: User | None = result.scalars().first()
            return user

    async def get_public_user_by_email(self, email: str) -> PublicUser | None:
        """Busca um usuário na tabela pública pelo e-mail.

        Utiliza o hash do e-mail para localização rápida e depois verifica
        a correspondência exata descriptografando o e-mail armazenado.

        Args:
            email: Endereço de e-mail do usuário.

        Returns:
            Objeto PublicUser se encontrado e verificado, None caso contrário.
        """
        ehash: str = hash_email(email)
        async with get_tenant_session("public") as db:
            stmt = select(PublicUser).where(PublicUser.email_hash == ehash)
            result = await db.execute(stmt)
            user: PublicUser | None = result.scalars().first()
        if user and decrypt_email(user.email_enc) == email:
            return user
        return None

    async def create(self, email: str, password: str, company_id: UUID) -> User:
        """Cria um novo usuário no schema do tenant e na tabela pública.

        Insere o usuário no schema da empresa com a senha hasheada e também
        cria o registro correspondente na tabela pública para autenticação.

        Args:
            email: Endereço de e-mail do novo usuário.
            password: Senha em texto plano do novo usuário.
            company_id: UUID da empresa à qual o usuário pertence.

        Returns:
            Objeto User recém-criado no schema do tenant.
        """
        async with get_tenant_session(str(company_id)) as db:
            usr: User = User(
                email=email,
                password=hash_password(password),
                company_id=company_id,
            )
            db.add(usr)
            await db.commit()
            await db.refresh(usr)

        await self.create_public_user(email, password, company_id)

        return usr

    async def create_public_user(
        self, email: str, raw_password: str, company_id: UUID
    ) -> PublicUser:
        """Cria um registro de usuário na tabela pública para autenticação cross-tenant.

        Armazena o hash do e-mail (para busca), o e-mail criptografado (para verificação),
        e o hash da senha (para autenticação).

        Args:
            email: Endereço de e-mail do usuário.
            raw_password: Senha em texto plano do usuário.
            company_id: UUID da empresa à qual o usuário pertence.

        Returns:
            Objeto PublicUser recém-criado.
        """
        ehash: str = hash_email(email)
        email_enc: bytes = encrypt_email(email)
        pwd_hash: str = hash_password(raw_password)
        user: PublicUser = PublicUser(
            email_hash=ehash,
            email_enc=email_enc,
            password_hash=pwd_hash,
            company_id=company_id,
        )
        async with get_tenant_session("public") as db:
            db.add(user)
            await db.commit()
            await db.refresh(user)
        return user
