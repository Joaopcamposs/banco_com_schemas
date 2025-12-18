from fastapi.testclient import TestClient

from src.api import app


def test_health_check():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "API está no ar!"}


def test_login_success(mocker):
    mock_user = mocker.Mock()
    mock_user.email_enc = b"encrypted_email"
    mock_user.empresa_id = "test-uuid"

    mocker.patch("src.api.authenticate_user", return_value=mock_user)
    mocker.patch("src.api.decrypt_email", return_value="test@example.com")
    mocker.patch("src.api.create_access_token", return_value="fake_token")

    client = TestClient(app)
    response = client.post(
        "/api/token", data={"username": "test@example.com", "password": "password"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] == "fake_token"
    assert data["token_type"] == "bearer"


def test_login_failure(mocker):
    mocker.patch("src.api.authenticate_user", return_value=None)

    client = TestClient(app)
    response = client.post(
        "/api/token", data={"username": "test@example.com", "password": "wrong"}
    )
    assert response.status_code == 400
    assert "Incorrect username or password" in response.json()["detail"]
