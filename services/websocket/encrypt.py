import secrets
import typing
import hashlib


def generate_salt(length: int = 16):
    return secrets.token_hex(length)


def generate_secret(salt: str, password: str):
    salted_password = f"{salt}{password}"
    secret = hashlib.sha256(salted_password.encode()).hexdigest()
    return secret
