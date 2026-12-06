"""Test fixtures: isolated SQLite database, seeded once per session.

DATABASE_URL is set before any app module is imported, so the app's own
engine points at the test database. No engine swapping needed.
"""

import os

os.environ["AUTH_RATE_LIMIT_ENABLED"] = "false"
os.environ["WAITLIST_WORKER_ENABLED"] = "false"
os.environ["ADMIN_MAIL_WORKER_ENABLED"] = "false"
os.environ["MFA_ENCRYPTION_KEY"] = "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
os.environ["DATABASE_URL"] = "sqlite:///./test_codezy.db"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine, get_db
from app.main import app

# Fresh database file for the test run
if os.path.exists("test_codezy.db"):
    os.remove("test_codezy.db")


def override_get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def _database():
    Base.metadata.create_all(bind=engine)
    from app.seed import seed

    seed()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def student_token(client):
    payload = {"name": "Test Student", "email": "student@test.dev", "password": "password123"}
    res = client.post("/api/v1/auth/register", json=payload)
    if res.status_code == 202 and res.json()["data"].get("development_verification_url"):
        token = res.json()["data"]["development_verification_url"].split("#token=", 1)[1]
        assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    else:
        assert res.status_code == 202
    res = client.post("/api/v1/auth/login", json={"email": payload["email"], "password": payload["password"]})
    assert res.status_code == 200, res.text
    return res.json()["data"]["access_token"]


@pytest.fixture()
def admin_token(client):
    # Other API tests use an already authenticated MFA session; MFA flow has dedicated tests.
    import uuid
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.core.security import create_access_token
    from app.core.mfa import encrypt
    from app.modules.users import User, AuthSession, AdminMFA
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email=="admin@codezy.dev"))
        factor=db.get(AdminMFA,user.id)
        if not factor: db.add(AdminMFA(user_id=user.id,secret_cipher=encrypt(user.id,"JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),enabled=True,last_step=-1))
        session_id=str(uuid.uuid4())
        db.add(AuthSession(id=session_id,user_id=user.id,expires_at=datetime.now(timezone.utc)+timedelta(hours=12),mfa_verified=True));db.commit()
        return create_access_token(user.id,user.role,session_id)
