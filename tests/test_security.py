"""Testes unitários para o módulo de segurança (security).

Testa a criação de tokens JWT e a autenticação de usuários,
incluindo cenários de sucesso e falha.
"""

import jwt
import pytest

from src.constants import SECRET_KEY, ALGORITHM
from src.security import authenticate_user, create_access_token
from src.utils import hash_password


def test_create_access_token() -> None:
    """Testa a criação de um token JWT com dados válidos."""
    data: dict[str, str] = {
        "sub": "testuser",
        "email": "test@example.com",
    }
    token: str = create_access_token(data)
    assert isinstance(token, str)

    payload: dict[str, str] = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"verify_exp": False},
    )
    assert payload["sub"] == "testuser"
    assert payload["email"] == "test@example.com"
    assert "exp" in payload


@pytest.mark.asyncio
async def test_authenticate_user_success(mocker) -> None:
    """Testa a autenticação bem-sucedida de um usuário com credenciais válidas."""
    mock_user = mocker.Mock()
    mock_user.password_hash = hash_password("password")

    mock_repo = mocker.patch("src.repositories.UserRepository")
    mock_instance = mocker.Mock()
    mock_repo.return_value = mock_instance
    mock_instance.get_public_user_by_email = mocker.AsyncMock(return_value=mock_user)

    mocker.patch("src.security.verify_password", return_value=True)

    result = await authenticate_user("test@example.com", "password")
    assert result == mock_user


@pytest.mark.asyncio
async def test_authenticate_user_failure_no_user(mocker) -> None:
    """Testa a falha de autenticação quando o usuário não existe."""
    mock_repo = mocker.patch("src.repositories.UserRepository")
    mock_instance = mocker.Mock()
    mock_repo.return_value = mock_instance
    mock_instance.get_public_user_by_email = mocker.AsyncMock(return_value=None)

    result = await authenticate_user("test@example.com", "password")
    assert result is None


@pytest.mark.asyncio
async def test_authenticate_user_failure_wrong_password(mocker) -> None:
    """Testa a falha de autenticação quando a senha está incorreta."""
    mock_user = mocker.Mock()
    mock_user.password_hash = hash_password("password")

    mock_repo = mocker.patch("src.repositories.UserRepository")
    mock_instance = mocker.Mock()
    mock_repo.return_value = mock_instance
    mock_instance.get_public_user_by_email = mocker.AsyncMock(return_value=mock_user)

    mocker.patch("src.security.verify_password", return_value=False)

    result = await authenticate_user("test@example.com", "wrongpassword")
    assert result is None
