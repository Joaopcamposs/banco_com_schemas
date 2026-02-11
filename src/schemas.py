"""Módulo de schemas Pydantic para validação de dados da API.

Define os schemas de entrada e saída para as rotas da API REST,
incluindo schemas para empresas, usuários e tokens JWT.
"""

from __future__ import annotations

from pydantic import BaseModel, UUID4


class CreateCompanySchema(BaseModel):
    """Schema de entrada para criação de uma nova empresa.

    Attributes:
        name: Nome da empresa a ser cadastrada.
    """

    name: str


class ReadCompanySchema(BaseModel):
    """Schema de saída para leitura de dados de uma empresa.

    Attributes:
        id: Identificador único (UUID) da empresa.
        name: Nome da empresa.
    """

    id: UUID4
    name: str


class CreateUserSchema(BaseModel):
    """Schema de entrada para criação de um novo usuário.

    Attributes:
        email: Endereço de e-mail do usuário.
        password: Senha em texto plano do usuário.
    """

    email: str
    password: str


class ReadUserSchema(BaseModel):
    """Schema de saída para leitura de dados de um usuário.

    Attributes:
        id: Identificador único (UUID) do usuário.
        email: Endereço de e-mail do usuário.
        company_id: Identificador único (UUID) da empresa do usuário.
    """

    id: UUID4
    email: str
    company_id: UUID4


class Token(BaseModel):
    """Schema de resposta contendo o token JWT de acesso.

    Attributes:
        access_token: Token JWT gerado para autenticação.
        token_type: Tipo do token (sempre 'bearer').
    """

    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Schema interno para dados extraídos do token JWT.

    Attributes:
        username: Nome de usuário (e-mail) extraído do token. Pode ser None.
    """

    username: str | None = None
