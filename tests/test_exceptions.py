from pathlib import Path
from unittest.mock import MagicMock

from sqlalchemy.exc import SQLAlchemyError

from auth import get_current_normal_user, get_current_user
from database import get_db
from main import app, logger


LOG_FILE = Path("logs/application.log")


def current_log_size():
    for handler in logger.handlers:
        handler.flush()
    return LOG_FILE.stat().st_size if LOG_FILE.exists() else 0


def read_new_log_entries(start_offset):
    for handler in logger.handlers:
        handler.flush()
    with LOG_FILE.open("r", encoding="utf-8") as log_file:
        log_file.seek(start_offset)
        return log_file.read()


def install_user_override(user_id=3):
    user = MagicMock()
    user.id = user_id
    user.role = "user"
    user.is_active = True
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_current_normal_user] = lambda: user
    return user


def test_e01_database_failure_during_ticket_creation(unauthenticated_client):
    install_user_override()
    mocked_db = MagicMock()
    mocked_db.commit.side_effect = SQLAlchemyError("E01 controlled database failure")
    app.dependency_overrides[get_db] = lambda: mocked_db
    try:
        log_offset = current_log_size()
        response = unauthenticated_client.post(
            "/tickets",
            json={
                "title": "Failure",
                "description": "Controlled",
                "category": "Technical",
                "priority": "High",
            },
        )
        new_entries = read_new_log_entries(log_offset)
        assert response.status_code == 500
        assert "E01" not in response.text
        assert "ERROR | support_ticket_app | Database failure during ticket creation" in new_entries
        assert "ERROR | support_ticket_app | Database failure | path=/tickets" in new_entries
    finally:
        app.dependency_overrides.clear()


def test_e02_database_failure_during_ticket_retrieval(unauthenticated_client):
    install_user_override()
    mocked_db = MagicMock()
    mocked_db.scalars.side_effect = SQLAlchemyError("E02 controlled database failure")
    app.dependency_overrides[get_db] = lambda: mocked_db
    try:
        log_offset = current_log_size()
        response = unauthenticated_client.get("/tickets")
        new_entries = read_new_log_entries(log_offset)
        assert response.status_code == 500
        assert "E02" not in response.text
        assert "ERROR | support_ticket_app | Database failure | path=/tickets" in new_entries
    finally:
        app.dependency_overrides.clear()


def test_e03_unexpected_exception_during_ticket_update(unauthenticated_client):
    install_user_override()
    ticket = MagicMock()
    ticket.id = 1
    ticket.user_id = 3
    ticket.title = "Original"
    mocked_db = MagicMock()
    mocked_db.get.return_value = ticket
    mocked_db.commit.side_effect = RuntimeError("E03 internal detail")
    app.dependency_overrides[get_db] = lambda: mocked_db
    try:
        log_offset = current_log_size()
        response = unauthenticated_client.put(
            "/tickets/1",
            json={
                "title": "Updated",
                "description": "Updated",
                "category": "General",
                "priority": "Low",
            },
        )
        new_entries = read_new_log_entries(log_offset)
        assert response.status_code == 500
        assert "E03" not in response.text
        assert "ERROR | support_ticket_app | Unexpected exception | path=/tickets/1" in new_entries
    finally:
        app.dependency_overrides.clear()


def test_e04_unexpected_exception_during_ticket_deletion(unauthenticated_client):
    install_user_override()
    ticket = MagicMock()
    ticket.id = 1
    ticket.user_id = 3
    mocked_db = MagicMock()
    mocked_db.get.return_value = ticket
    mocked_db.commit.side_effect = RuntimeError("E04 internal detail")
    app.dependency_overrides[get_db] = lambda: mocked_db
    try:
        log_offset = current_log_size()
        response = unauthenticated_client.delete("/tickets/1")
        new_entries = read_new_log_entries(log_offset)
        assert response.status_code == 500
        assert "E04" not in response.text
        assert "ERROR | support_ticket_app | Unexpected exception | path=/tickets/1" in new_entries
    finally:
        app.dependency_overrides.clear()


def test_e05_mocked_dependency_raises(unauthenticated_client):
    def failing_dependency():
        raise RuntimeError("E05 internal detail")

    app.dependency_overrides[get_current_user] = failing_dependency
    try:
        log_offset = current_log_size()
        response = unauthenticated_client.get("/tickets")
        new_entries = read_new_log_entries(log_offset)
        assert response.status_code == 500
        assert "E05" not in response.text
        assert "ERROR | support_ticket_app | Unexpected exception | path=/tickets" in new_entries
    finally:
        app.dependency_overrides.clear()


def test_e06_database_dependency_failure(unauthenticated_client):
    def failing_db_dependency():
        raise RuntimeError("E06 internal detail")
        yield

    install_user_override()
    app.dependency_overrides[get_db] = failing_db_dependency
    try:
        log_offset = current_log_size()
        response = unauthenticated_client.get("/tickets")
        new_entries = read_new_log_entries(log_offset)
        assert response.status_code == 500
        assert "E06" not in response.text
        assert "ERROR | support_ticket_app | Unexpected exception | path=/tickets" in new_entries
    finally:
        app.dependency_overrides.clear()
