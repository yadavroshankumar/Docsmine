import uuid

import jwt
import pytest
from cryptography.fernet import Fernet
from pydantic import ValidationError

from app.config import settings
from app.schemas import SignupRequest
from app.security import (
    create_access_token,
    decode_access_token,
    decrypt_secret,
    encrypt_secret,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("correct horse")
    assert h != "correct horse"
    assert verify_password("correct horse", h)
    assert not verify_password("wrong", h)


def test_token_roundtrip():
    uid = uuid.uuid4()
    assert decode_access_token(create_access_token(uid)) == uid


def test_tampered_token_rejected():
    token = create_access_token(uuid.uuid4())
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token + "x")


def test_api_key_encryption(monkeypatch):
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())
    encrypted = encrypt_secret("sk-test-123")
    assert "sk-test-123" not in encrypted
    assert decrypt_secret(encrypted) == "sk-test-123"


def test_signup_requires_consent():
    with pytest.raises(ValidationError):
        SignupRequest(
            email="a@b.com", password="longenough", full_name="A", country="US",
            occupation="Student", purpose="Study", consent=False,
        )