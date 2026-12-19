from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from auth import get_current_user
from database import get_db
from main import app
from models import SupportTicket


def test_mock_get_success(unauthenticated_client):
    ticket = SimpleNamespace(
        id=7,
        title="Mock ticket",
        description="Mock description",
        category="Technical",
        priority="High",
        status="Open",
        user_id=3,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    mocked_db = MagicMock()
    mocked_db.scalars.return_value.all.return_value = [ticket]

    mocked_user = SimpleNamespace(id=3, role="user", is_active=True)
    app.dependency_overrides[get_db] = lambda: mocked_db
    app.dependency_overrides[get_current_user] = lambda: mocked_user
    try:
        response = unauthenticated_client.get("/tickets")
        assert response.status_code == 200
        assert response.json()[0]["title"] == "Mock ticket"
        mocked_db.scalars.assert_called()
    finally:
        app.dependency_overrides.clear()


def test_mock_get_ticket_not_found(unauthenticated_client):
    mocked_db = MagicMock()
    mocked_db.get.return_value = None
    mocked_user = SimpleNamespace(id=3, role="user", is_active=True)
    app.dependency_overrides[get_db] = lambda: mocked_db
    app.dependency_overrides[get_current_user] = lambda: mocked_user
    try:
        response = unauthenticated_client.get("/tickets/999")
        assert response.status_code == 404
        assert response.json() == {"detail": "Ticket not found"}
        mocked_db.get.assert_called_once()
    finally:
        app.dependency_overrides.clear()


def test_mock_post_ticket_creation(unauthenticated_client):
    mocked_db = MagicMock()
    mocked_db.refresh.side_effect = lambda ticket: setattr(ticket, "id", 25)
    mocked_user = SimpleNamespace(id=3, role="user", is_active=True)
    app.dependency_overrides[get_db] = lambda: mocked_db
    app.dependency_overrides[get_current_user] = lambda: mocked_user

    # This dependency is the normal-user dependency used by ticket creation.
    from auth import get_current_normal_user
    app.dependency_overrides[get_current_normal_user] = lambda: mocked_user
    try:
        response = unauthenticated_client.post(
            "/tickets",
            json={
                "title": "Created by mock",
                "description": "Mocked dependency",
                "category": "General",
                "priority": "Medium",
            },
        )
        assert response.status_code == 201
        assert response.json()["id"] == 25
        mocked_db.add.assert_called_once()
        mocked_db.commit.assert_called_once()
    finally:
        app.dependency_overrides.clear()


def test_mocked_exception_is_safe_and_logged(unauthenticated_client):
    mocked_db = MagicMock()
    mocked_db.scalars.side_effect = RuntimeError("internal-secret-detail")
    mocked_user = SimpleNamespace(id=3, role="user", is_active=True)
    app.dependency_overrides[get_db] = lambda: mocked_db
    app.dependency_overrides[get_current_user] = lambda: mocked_user
    try:
        with patch("main.logger.exception") as mocked_log:
            response = unauthenticated_client.get("/tickets")
        assert response.status_code == 500
        assert "internal-secret-detail" not in response.text
        mocked_log.assert_called()
    finally:
        app.dependency_overrides.clear()
