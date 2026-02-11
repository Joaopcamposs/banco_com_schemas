"""Módulo de constantes e configurações da aplicação.

Centraliza todas as configurações do projeto, incluindo credenciais de banco de dados,
chaves de criptografia, configurações de autenticação JWT e contextos de segurança.
"""

import base64
from pathlib import Path

from dotenv import load_dotenv
from fastapi.security import OAuth2PasswordBearer
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    """Configurações da aplicação carregadas a partir de variáveis de ambiente.

    Utiliza pydantic-settings para carregar automaticamente variáveis de ambiente
    correspondentes aos nomes dos campos (case-insensitive).
    """

    db_host: str = "localhost"
    db_password: str = "password"
    db_user: str = "postgres"
    db_name: str = "postgres"
    first_user_email: str = "admin@example.com"
    first_user_password: str = "1234"
    first_user_cpf: str = "00000000000"
    app_aes_key: str = base64.b64encode(b"0" * 32).decode()  # Weak default for demo
    secret_key: str = "default-secret-key-change-in-prod"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30


settings: Settings = Settings()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR: Path = Path(__file__).resolve().parent.parent

DB_HOST: str = settings.db_host
DB_PASSWORD: str = settings.db_password
DB_USER: str = settings.db_user
DB_NAME: str = settings.db_name
FIRST_USER_EMAIL: str = settings.first_user_email
FIRST_USER_PASSWORD: str = settings.first_user_password
FIRST_USER_CPF: str = settings.first_user_cpf

AES_KEY: bytes = base64.b64decode(settings.app_aes_key)

SECRET_KEY: str = settings.secret_key
ALGORITHM: str = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES: int = settings.access_token_expire_minutes

oauth2_scheme: OAuth2PasswordBearer = OAuth2PasswordBearer(
    tokenUrl="api/token",
)
