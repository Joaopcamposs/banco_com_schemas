import jwt
import pytest

from src.constantes import SECRET_KEY, ALGORITHM
from src.seguranca import authenticate_user, create_access_token
from src.executores import hash_password


def test_create_access_token():
    data = {"sub": "testuser", "email": "test@example.com"}
    token = create_access_token(data)
    assert isinstance(token, str)

    payload = jwt.decode(
        token, SECRET_KEY, algorithms=[ALGORITHM], options={"verify_exp": False}
    )
    assert payload["sub"] == "testuser"
    assert payload["email"] == "test@example.com"
    assert "exp" in payload


@pytest.mark.asyncio
async def test_authenticate_user_success(mocker):
    mock_user = mocker.Mock()
    mock_user.password_hash = hash_password("password")

    mock_repo = mocker.patch("src.repositorios.UserRepository")
    mock_instance = mocker.Mock()
    mock_repo.return_value = mock_instance
    mock_instance.get_public_user_by_email = mocker.AsyncMock(return_value=mock_user)

    mocker.patch("src.executores.verify_password", return_value=True)

    result = await authenticate_user("test@example.com", "password")
    assert result == mock_user


@pytest.mark.asyncio
async def test_authenticate_user_failure_no_user(mocker):
    mock_repo = mocker.patch("src.repositorios.UserRepository")
    mock_instance = mocker.Mock()
    mock_repo.return_value = mock_instance
    mock_instance.get_public_user_by_email = mocker.AsyncMock(return_value=None)

    result = await authenticate_user("test@example.com", "password")
    assert result is None


@pytest.mark.asyncio
async def test_authenticate_user_failure_wrong_password(mocker):
    mock_user = mocker.Mock()
    mock_user.password_hash = hash_password("password")

    mock_repo = mocker.patch("src.repositorios.UserRepository")
    mock_instance = mocker.Mock()
    mock_repo.return_value = mock_instance
    mock_instance.get_public_user_by_email = mocker.AsyncMock(return_value=mock_user)

    mocker.patch("src.executores.verify_password", return_value=False)

    result = await authenticate_user("test@example.com", "wrongpassword")
    assert result is None
