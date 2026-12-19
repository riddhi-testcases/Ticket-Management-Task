from datetime import datetime

from models import SupportTicket


def test_user_dashboard_is_user_specific(authenticated_user_client, normal_user, second_user, db_session, test_ticket):
    now = datetime.utcnow()
    second_ticket = SupportTicket(
        title="Second user's ticket",
        description="Private",
        category="General",
        priority="Low",
        status="Closed",
        created_at=now,
        updated_at=now,
        user_id=second_user.id,
    )
    db_session.add(second_ticket)
    db_session.commit()

    response = authenticated_user_client.get("/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == normal_user.id
    assert body["total_tickets"] == 1
    assert body["open_tickets"] == 1
    assert all(ticket["id"] == test_ticket.id for ticket in body["recent_tickets"])


def test_role_cannot_cross_dashboard(authenticated_admin_client, normal_user):
    assert authenticated_admin_client.get("/dashboard").status_code == 403
    authenticated_admin_client.post("/logout")
    authenticated_admin_client.post(
        "/login",
        json={"email": normal_user.email, "password": "Password123"},
    )
    assert authenticated_admin_client.get("/admin/dashboard").status_code == 403
