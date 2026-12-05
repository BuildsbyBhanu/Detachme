import os
import tempfile

# Configure a temp SQLite database BEFORE importing anything from app, so the
# app engine, the TestClient, and the scan pipeline (which creates its own
# SessionLocal from app.db) all use the same isolated database.
_TEST_DB_DIR = tempfile.mkdtemp(prefix="detachme-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_DIR}/test_detachme.db"
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("DEBUG", "false")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import Base, engine, get_db
from app.main import app

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Create all tables once for the test session."""
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()


@pytest.fixture
def db():
    """A database session bound to the shared test engine.

    Rollback on teardown undoes writes made through this session; writes made
    by the pipeline (its own session) are cleaned up by per-test deletes where
    they would leak into other tests.
    """
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db):
    """TestClient wired to the shared test database."""
    def override_get_db():
        try:
            yield db
        except Exception:
            db.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def test_user_data():
    return {"email": "test@example.com", "password": "password123"}


@pytest.fixture
def auth_headers(client, test_user_data):
    """Register a user and return auth headers for them."""
    client.post("/api/v1/auth/register", json=test_user_data)
    response = client.post("/api/v1/auth/login", json=test_user_data)
    token = response.json()["data"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}
