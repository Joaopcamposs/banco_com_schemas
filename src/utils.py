"""Módulo de utilitários para criptografia e hashing.

Contém funções auxiliares para hash de e-mail (SHA-256), criptografia/descriptografia
de e-mail (AES-GCM), e hash/verificação de senhas (bcrypt).
"""

import hashlib
import os

import bcrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.constants import AES_KEY


def hash_email(email: str) -> str:
    """Gera o hash SHA-256 de um endereço de e-mail.

    O e-mail é normalizado (lowercase e sem espaços) antes do hashing
    para garantir consistência nas buscas.

    Args:
        email: Endereço de e-mail a ser hasheado.

    Returns:
        String hexadecimal de 64 caracteres representando o hash SHA-256.
    """
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def encrypt_email(email: str) -> bytes:
    """Criptografa um endereço de e-mail usando AES-GCM.

    Gera um nonce aleatório de 12 bytes e concatena com o ciphertext
    para armazenamento seguro.

    Args:
        email: Endereço de e-mail a ser criptografado.

    Returns:
        Bytes contendo nonce (12 bytes) + ciphertext.
    """
    aesgcm: AESGCM = AESGCM(AES_KEY)
    nonce: bytes = os.urandom(12)
    ct: bytes = aesgcm.encrypt(nonce, email.encode(), None)
    return nonce + ct


def decrypt_email(data: bytes) -> str:
    """Descriptografa um endereço de e-mail previamente criptografado com AES-GCM.

    Separa o nonce (primeiros 12 bytes) do ciphertext e realiza a descriptografia.

    Args:
        data: Bytes contendo nonce + ciphertext.

    Returns:
        Endereço de e-mail descriptografado em texto plano.
    """
    aesgcm: AESGCM = AESGCM(AES_KEY)
    nonce: bytes = data[:12]
    ct: bytes = data[12:]
    return aesgcm.decrypt(nonce, ct, None).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se uma senha em texto plano corresponde ao hash armazenado.

    Args:
        plain_password: Senha em texto plano fornecida pelo usuário.
        hashed_password: Hash da senha armazenado no banco de dados.

    Returns:
        True se a senha corresponder ao hash, False caso contrário.
    """
    return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())


def hash_password(password: str) -> str:
    """Gera o hash bcrypt de uma senha em texto plano.

    Args:
        password: Senha em texto plano a ser hasheada.

    Returns:
        String contendo o hash bcrypt da senha.
    """
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
