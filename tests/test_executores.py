
from src.executores import (
    hash_email,
    encrypt_email,
    decrypt_email,
    verify_password,
    hash_password,
)


def test_hash_email():
    email = "test@example.com"
    hashed = hash_email(email)
    assert isinstance(hashed, str)
    assert len(hashed) == 64  # sha256 hex length
    assert hash_email(email.lower()) == hashed  # already lower
    assert hash_email("other@example.com") != hashed


def test_encrypt_decrypt_email():
    email = "test@example.com"
    encrypted = encrypt_email(email)
    assert isinstance(encrypted, bytes)
    decrypted = decrypt_email(encrypted)
    assert decrypted == email


def test_hash_and_verify_password():
    pwd = "password123"
    hashed = hash_password(pwd)
    assert verify_password(pwd, hashed)
    assert not verify_password("wrongpassword", hashed)
