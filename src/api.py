"""Módulo principal da API FastAPI.

Define a aplicação FastAPI, os roteadores (login, empresas, usuários),
e os endpoints REST para autenticação, CRUD de empresas e CRUD de usuários.
Inclui o lifespan para inicialização automática da primeira empresa e usuário.
"""

import os
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
from datetime import timedelta
from typing import Annotated

from fastapi import FastAPI, APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from src.constants import ACCESS_TOKEN_EXPIRE_MINUTES
from src.utils import decrypt_email
from src.models import PublicUser, User
from src.repositories import CompanyRepository, UserRepository
from src.schemas import (
    ReadCompanySchema,
    CreateCompanySchema,
    ReadUserSchema,
    CreateUserSchema,
    Token,
)
from src.security import (
    create_access_token,
    get_current_user,
    authenticate_user,
    current_user,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Gerenciador de ciclo de vida da aplicação FastAPI.

    Na inicialização, cria a primeira empresa e usuário caso o ambiente
    não seja de teste e ainda não existam tenants no banco de dados.
    """
    if not os.getenv("TESTING"):
        from src.database import create_first_company_and_user

        await create_first_company_and_user()
    yield


app: FastAPI = FastAPI(
    title="API Base System Backend",
    description="REST APIs",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)


@app.get("/")
async def health_check() -> dict[str, str]:
    """Endpoint de verificação de saúde da API.

    Returns:
        Dicionário com mensagem indicando que a API está funcionando.
    """
    return {"message": "API is running!"}


security_router: APIRouter = APIRouter(prefix="/api", tags=["Login"])


@security_router.post("/token")
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    """Endpoint de autenticação que retorna um token JWT.

    Recebe credenciais via formulário OAuth2 e retorna um token de acesso
    caso as credenciais sejam válidas.

    Args:
        form_data: Dados do formulário contendo username (e-mail) e password.

    Returns:
        Objeto Token com o access_token e token_type.

    Raises:
        HTTPException: Se as credenciais forem inválidas (400).
    """
    user: PublicUser | None = await authenticate_user(
        form_data.username, form_data.password
    )
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token_expires: timedelta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token: str = create_access_token(
        data={
            "email": decrypt_email(user.email_enc),
            "company_id": str(user.company_id),
        },
        expires_delta=access_token_expires,
    )
    return Token(access_token=access_token, token_type="bearer")


@security_router.get("/users/me/", response_model=ReadUserSchema)
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Retorna os dados do usuário autenticado.

    Args:
        current_user: Usuário atual obtido via dependência de autenticação.

    Returns:
        Dados do usuário autenticado.
    """
    return current_user


company_router: APIRouter = APIRouter(
    prefix="/api/v1",
    tags=["Companies"],
    dependencies=[Depends(get_current_user)],
)


@company_router.get("/companies", response_model=list[ReadCompanySchema])
async def list_companies(
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[ReadCompanySchema]:
    """Lista todas as empresas do tenant do usuário autenticado.

    Args:
        current_user: Usuário atual obtido via dependência de autenticação.

    Returns:
        Lista de empresas do tenant.
    """
    companies = await CompanyRepository().list(str(current_user.company_id))
    return companies


@company_router.post("/companies", response_model=ReadCompanySchema)
async def create_company(payload: CreateCompanySchema) -> ReadCompanySchema:
    """Cria uma nova empresa com seu próprio schema de tenant.

    Args:
        payload: Dados da empresa a ser criada (nome).

    Returns:
        Dados da empresa recém-criada.
    """
    company = await CompanyRepository().create(payload.name)
    return company


user_router: APIRouter = APIRouter(
    prefix="/api/v1",
    tags=["Users"],
    dependencies=[Depends(get_current_user)],
)


@user_router.get("/users", response_model=list[ReadUserSchema])
async def list_users() -> list[ReadUserSchema]:
    """Lista todos os usuários da empresa do usuário autenticado.

    Returns:
        Lista de usuários da empresa.
    """
    authenticated_user: User = current_user.get()

    users = await UserRepository().list(authenticated_user.company_id)
    return users


@user_router.post("/users", response_model=ReadUserSchema)
async def create_user(
    payload: CreateUserSchema,
) -> ReadUserSchema:
    """Cria um novo usuário na empresa do usuário autenticado.

    Args:
        payload: Dados do usuário a ser criado (e-mail e senha).

    Returns:
        Dados do usuário recém-criado.
    """
    authenticated_user: User = current_user.get()

    user = await UserRepository().create(
        payload.email, payload.password, authenticated_user.company_id
    )
    return user


app.include_router(security_router)
app.include_router(company_router)
app.include_router(user_router)
