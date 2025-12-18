import base64
from pathlib import Path

from dotenv import load_dotenv
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from pydantic import ConfigDict
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    db_host: str = "localhost"
    db_password: str = "password"
    db_user: str = "postgres"
    db_name: str = "postgres"
    email_primeiro_usuario: str = "admin@example.com"
    senha_primeiro_usuario: str = "1234"
    cpf_primeiro_usuario: str = "00000000000"
    app_aes_key: str = base64.b64encode(b"0" * 32).decode()  # Weak default for demo
    secret_key: str = "default-secret-key-change-in-prod"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = ConfigDict(env_file=".env")


settings = Settings()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

DB_HOST = settings.db_host
DB_PASSWORD = settings.db_password
DB_USER = settings.db_user
DB_NAME = settings.db_name
EMAIL_PRIMEIRO_USUARIO = settings.email_primeiro_usuario
SENHA_PRIMEIRO_USUARIO = settings.senha_primeiro_usuario
CPF_PRIMEIRO_USUARIO = settings.cpf_primeiro_usuario

AES_KEY = base64.b64decode(settings.app_aes_key)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="api/token",
    scopes={"me": "Read information about the current user.", "items": "Read items."},
)
