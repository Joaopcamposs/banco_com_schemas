"""Testes unitários para o módulo de utilitários (utils).

Testa as funções de hash de e-mail, criptografia/descriptografia de e-mail,
e hash/verificação de senhas.
"""

from src.utils import (
    hash_email,
    encrypt_email,
    decrypt_email,
    verify_password,
    hash_password,
)


def test_hash_email() -> None:
    """Testa a geração de hash SHA-256 para e-mails."""
    email: str = "test@example.com"
    hashed: str = hash_email(email)
    assert isinstance(hashed, str)
    assert len(hashed) == 64  # sha256 hex length
    assert hash_email(email.lower()) == hashed  # already lower
    assert hash_email("other@example.com") != hashed


def test_encrypt_decrypt_email() -> None:
    """Testa a criptografia e descriptografia de e-mails com AES-GCM."""
    email: str = "test@example.com"
    encrypted: bytes = encrypt_email(email)
    assert isinstance(encrypted, bytes)
    decrypted: str = decrypt_email(encrypted)
    assert decrypted == email


def test_hash_and_verify_password() -> None:
    """Testa o hash e a verificação de senhas com bcrypt."""
    pwd: str = "password123"
    hashed: str = hash_password(pwd)
    assert verify_password(pwd, hashed)
    assert not verify_password("wrongpassword", hashed)
