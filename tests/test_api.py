"""Testes unitários para os endpoints da API.

Testa o health check, login com sucesso e login com falha,
utilizando mocks para isolar a camada de autenticação.
"""

from fastapi.testclient import TestClient

from src.api import app


def test_health_check() -> None:
    """Testa o endpoint de verificação de saúde da API."""
    client: TestClient = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "API is running!"}


def test_login_success(mocker) -> None:
    """Testa o login com credenciais válidas retornando um token JWT."""
    mock_user = mocker.Mock()
    mock_user.email_enc = b"encrypted_email"
    mock_user.company_id = "test-uuid"

    mocker.patch("src.api.authenticate_user", return_value=mock_user)
    mocker.patch("src.api.decrypt_email", return_value="test@example.com")
    mocker.patch("src.api.create_access_token", return_value="fake_token")

    client: TestClient = TestClient(app)
    response = client.post(
        "/api/token",
        data={"username": "test@example.com", "password": "password"},
    )
    assert response.status_code == 200
    data: dict[str, str] = response.json()
    assert data["access_token"] == "fake_token"
    assert data["token_type"] == "bearer"


def test_login_failure(mocker) -> None:
    """Testa o login com credenciais inválidas retornando erro 400."""
    mocker.patch("src.api.authenticate_user", return_value=None)

    client: TestClient = TestClient(app)
    response = client.post(
        "/api/token",
        data={"username": "test@example.com", "password": "wrong"},
    )
    assert response.status_code == 400
    assert "Incorrect username or password" in response.json()["detail"]
