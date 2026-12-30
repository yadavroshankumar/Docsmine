import uuid
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet

from app.config import settings

_hasher = PasswordHasher()
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def create_access_token(user_id: uuid.UUID) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> uuid.UUID:
    """Raises jwt.PyJWTError if the token is invalid or expired."""
    payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    return uuid.UUID(payload["sub"])


def encrypt_secret(plain: str) -> str:
    return Fernet(settings.encryption_key.encode()).encrypt(plain.encode()).decode()


def decrypt_secret(token: str) -> str:
    return Fernet(settings.encryption_key.encode()).decrypt(token.encode()).decode()