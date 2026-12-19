import pytest
from auth import hash_password
from models import User


def test_register_success(test_app):
    response = test_app.post(
        "/register",
        json={
            "name": "New User",
            "email": "newuser@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "newuser@example.com"
    assert "password" not in response.json()


def test_duplicate_registration(test_app, normal_user):
    response = test_app.post(
        "/register",
        json={
            "name": "Duplicate",
            "email": normal_user.email,
            "password": "Password123",
        },
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Email already registered"}


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "Test", "email": "invalid", "password": "Password123"},
        {"name": "", "email": "test@example.com", "password": "Password123"},
        {"name": "Test", "email": "test@example.com", "password": "short"},
        {"name": "Test", "email": "test@example.com", "password": "Password123", "role": "admin"},
    ],
)
def test_registration_validation(test_app, payload):
    response = test_app.post("/register", json=payload)
    assert response.status_code == 422


def test_registration_missing_name(test_app):
    response = test_app.post(
        "/register",
        json={"email": "missing-name@example.com", "password": "Password123"},
    )
    assert response.status_code == 422


def test_login_success(authenticated_user_client, normal_user):
    response = authenticated_user_client.get("/dashboard")
    assert response.status_code == 200
    assert response.json()["user_id"] == normal_user.id


def test_failed_login(test_app, normal_user):
    response = test_app.post(
        "/login",
        json={"email": normal_user.email, "password": "WrongPassword"},
    )
    assert response.status_code == 401


def test_logout_then_protected_request(authenticated_user_client):
    logout = authenticated_user_client.post("/logout")
    assert logout.status_code == 200
    protected = authenticated_user_client.get("/dashboard")
    assert protected.status_code == 401


def test_unregistered_email(test_app):
    response = test_app.post(
        "/login",
        json={"email": "missing@example.com", "password": "Password123"},
    )
    assert response.status_code == 401


def test_inactive_account(test_app, db_session):
    inactive = User(
        name="Inactive User",
        email="inactive@example.com",
        password=hash_password("Password123"),
        role="user",
        is_active=False,
    )
    db_session.add(inactive)
    db_session.commit()

    response = test_app.post(
        "/login",
        json={"email": inactive.email, "password": "Password123"},
    )
    assert response.status_code == 401
