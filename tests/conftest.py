import os
import secrets
from datetime import datetime

os.environ.setdefault("SESSION_SECRET", secrets.token_hex(32))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main as main_module
from auth import hash_password
from cache import _cache
from database import Base, get_db
from models import SupportTicket, User


app = main_module.app


@pytest.fixture(scope="function")
def test_db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(test_db_engine):
    testing_session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_db_engine,
    )
    db = testing_session()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def test_app(db_session, monkeypatch):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    monkeypatch.setattr(main_module, "init_db", lambda: None)
    app.dependency_overrides[get_db] = override_get_db
    _cache.clear()
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def unauthenticated_client(test_app):
    return test_app


@pytest.fixture
def normal_user(db_session):
    user = User(
        name="Test User",
        email="user@example.com",
        password=hash_password("Password123"),
        role="user",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def second_user(db_session):
    user = User(
        name="Second User",
        email="second@example.com",
        password=hash_password("Password123"),
        role="user",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def administrator(db_session):
    admin = User(
        name="Test Administrator",
        email="admin@example.com",
        password=hash_password("AdminPassword123"),
        role="admin",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


@pytest.fixture
def authenticated_user_client(test_app, normal_user):
    test_app.post(
        "/login",
        json={"email": normal_user.email, "password": "Password123"},
    )
    return test_app


@pytest.fixture
def authenticated_admin_client(test_app, administrator):
    test_app.post(
        "/login",
        json={"email": administrator.email, "password": "AdminPassword123"},
    )
    return test_app


@pytest.fixture
def test_ticket(db_session, normal_user):
    now = datetime.utcnow()
    ticket = SupportTicket(
        title="Test ticket",
        description="Test ticket description",
        category="Technical",
        priority="Medium",
        status="Open",
        created_at=now,
        updated_at=now,
        user_id=normal_user.id,
    )
    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)
    return ticket
