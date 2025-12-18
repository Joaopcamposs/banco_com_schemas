from uuid import UUID, uuid4

from sqlalchemy import select

from src.banco_de_dados import (
    create_tenant_schema,
    get_tenant_session,
)
from src.executores import hash_email, decrypt_email, encrypt_email, hash_password
from src.models import Usuario, Empresa, UsuariosPublicos


class CompanyRepository:
    async def list(self, schema_id: str) -> list[Empresa]:
        async with get_tenant_session(schema_id) as db:
            result = await db.execute(select(Empresa))
            empresas = result.scalars().all()
            return empresas

    async def create(self, name: str, id_empresa: UUID | None = None) -> Empresa:
        # cria schema e tabelas
        id_empresa = id_empresa or uuid4()

        await create_tenant_schema(str(id_empresa))
        async with get_tenant_session(str(id_empresa)) as db:
            emp = Empresa(nome=name, id=id_empresa)
            db.add(emp)
            await db.commit()
            await db.refresh(emp)
            return emp


class UserRepository:
    async def list(self, empresa_id: UUID) -> list[Usuario]:
        async with get_tenant_session(str(empresa_id)) as db:
            result = await db.execute(select(Usuario))
            usuarios = result.scalars().all()
            return usuarios

    async def get_user_by_email_and_empresa_id(
        self, email: str, empresa_id: UUID
    ) -> Usuario | None:
        async with get_tenant_session(str(empresa_id)) as db:
            stmt = select(Usuario).where(Usuario.email == email)
            result = await db.execute(stmt)
            usuario = result.scalars().first()
            return usuario

    async def get_public_user_by_email(self, email: str) -> UsuariosPublicos | None:
        ehash = hash_email(email)
        async with get_tenant_session("public") as db:
            stmt = select(UsuariosPublicos).where(UsuariosPublicos.email_hash == ehash)
            result = await db.execute(stmt)
            user = result.scalars().first()
        if user and decrypt_email(user.email_enc) == email:
            return user
        return None

    async def create(self, email: str, senha: str, empresa_id: UUID) -> Usuario:
        async with get_tenant_session(str(empresa_id)) as db:
            usr = Usuario(email=email, senha=hash_password(senha), empresa_id=empresa_id)
            db.add(usr)
            await db.commit()
            await db.refresh(usr)

        await self.create_public_user(email, senha, empresa_id)

        return usr

    async def create_public_user(self, email: str, raw_password: str, empresa_id: UUID):
        ehash = hash_email(email)
        # já criptografa email e gera hash
        email_enc = encrypt_email(email)
        pwd_hash = hash_password(
            raw_password
        )  # sua função de hash de senha (bcrypt, argon2...)
        user = UsuariosPublicos(
            email_hash=ehash,
            email_enc=email_enc,
            password_hash=pwd_hash,
            empresa_id=empresa_id,
        )
        async with get_tenant_session("public") as db:
            db.add(user)
            await db.commit()
            await db.refresh(user)
        return user
