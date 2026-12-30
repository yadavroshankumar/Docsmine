import os
import tempfile

from cryptography.fernet import Fernet

# These must be set BEFORE any `app` module is imported, because settings load at import time.
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://docmine:docmine@localhost:5432/docmine_test"
)
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-0123456789"
os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode()
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="docmine_test_uploads_")

import pytest  # noqa: E402


def make_pdf(pages: list[str]) -> bytes:
    """Build a small text PDF with a header, a body and a printed page number."""
    import pymupdf

    doc = pymupdf.open()
    for number, body in enumerate(pages, start=1):
        page = doc.new_page()  # A4: 842 points tall
        page.insert_text((72, 40), "Chapter Header")
        page.insert_textbox(pymupdf.Rect(72, 100, 520, 700), body, fontsize=11)
        page.insert_text((290, 810), str(number))
    return doc.tobytes()


@pytest.fixture(scope="session")
def migrated_db():
    import psycopg
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.engine import make_url

    url = make_url(TEST_DB_URL)
    admin_dsn = url.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (url.database,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{url.database}"')

    command.upgrade(Config("alembic.ini"), "head")  # also proves the migrations work


@pytest.fixture()
def client(migrated_db):
    from fastapi.testclient import TestClient
    from sqlalchemy import text

    from app.db import engine
    from app.main import app

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users, documents CASCADE"))
    with TestClient(app) as c:
        yield c


def _signup(client, email: str) -> dict:
    r = client.post(
        "/auth/signup",
        json={
            "email": email,
            "password": "longenough123",
            "full_name": "Test User",
            "country": "US",
            "occupation": "Student",
            "purpose": "Testing",
            "consent": True,
        },
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def auth_headers(client):
    return _signup(client, "alice@example.com")


@pytest.fixture()
def other_headers(client):
    return _signup(client, "bob@example.com")