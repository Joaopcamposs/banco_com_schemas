"""Módulo de segurança e autenticação.

Responsável pela autenticação de usuários, criação e validação de tokens JWT,
e gerenciamento do usuário atual via ContextVar para acesso thread-safe.
"""

from contextvars import ContextVar
from datetime import timedelta, datetime
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from starlette import status

from src.constants import SECRET_KEY, ALGORITHM, oauth2_scheme
from src.utils import verify_password
from src.models import User, PublicUser

current_user: ContextVar[User] = ContextVar("current_user")


async def authenticate_user(username: str, password: str) -> PublicUser | None:
    """Autentica um usuário com base no e-mail e senha fornecidos.

    Busca o usuário na tabela pública pelo e-mail e verifica se a senha
    corresponde ao hash armazenado.

    Args:
        username: Endereço de e-mail do usuário.
        password: Senha em texto plano fornecida pelo usuário.

    Returns:
        Objeto PublicUser se a autenticação for bem-sucedida, None caso contrário.
    """
    from src.repositories import UserRepository

    user: PublicUser | None = await UserRepository().get_public_user_by_email(username)

    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_access_token(
    data: dict[str, str], expires_delta: timedelta | None = None
) -> str:
    """Cria um token JWT de acesso com os dados fornecidos.

    Args:
        data: Dicionário com os dados a serem codificados no token
              (ex: email, id da empresa).
        expires_delta: Tempo de expiração do token. Se não fornecido,
                       o padrão é 15 minutos.

    Returns:
        String contendo o token JWT codificado.
    """
    to_encode: dict[str, str | datetime] = data.copy()
    if expires_delta:
        expire: datetime = datetime.now() + expires_delta
    else:
        expire = datetime.now() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt: str = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    """Obtém o usuário atual a partir do token JWT.

    Decodifica o token, extrai o e-mail e o ID da empresa, busca o usuário
    no schema do tenant e armazena na ContextVar para acesso posterior.

    Args:
        token: Token JWT Bearer extraído do cabeçalho Authorization.

    Returns:
        Objeto User do usuário autenticado.

    Raises:
        HTTPException: Se o token for inválido ou o usuário não for encontrado (401).
    """
    from src.repositories import UserRepository

    authenticate_value: str = "Bearer"
    credentials_exception: HTTPException = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": authenticate_value},
    )
    try:
        payload: dict[str, str] = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str | None = payload.get("email")
        company_id: str | None = payload.get("company_id")
        if email is None:
            raise credentials_exception
    except (InvalidTokenError, ValidationError):
        raise credentials_exception

    user: User | None = await UserRepository().get_user_by_email_and_company_id(
        email, company_id
    )

    if user is None:
        raise credentials_exception

    current_user.set(user)

    return user
