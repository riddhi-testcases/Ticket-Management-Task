def test_admin_dashboard_and_lists(authenticated_admin_client, normal_user, test_ticket):
    dashboard = authenticated_admin_client.get("/admin/dashboard")
    assert dashboard.status_code == 200
    body = dashboard.json()
    assert body["total_users"] >= 1
    assert body["total_tickets"] >= 1
    assert body["open_tickets"] >= 1

    users = authenticated_admin_client.get("/admin/users")
    assert users.status_code == 200
    assert all("password" not in user for user in users.json())

    tickets = authenticated_admin_client.get("/admin/tickets")
    assert tickets.status_code == 200
    assert tickets.json()[0]["user"]["id"] == normal_user.id


def test_admin_update_and_delete(authenticated_admin_client, test_ticket):
    updated = authenticated_admin_client.patch(
        f"/admin/tickets/{test_ticket.id}",
        json={"status": "In Progress", "priority": "High"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "In Progress"
    assert updated.json()["priority"] == "High"

    deleted = authenticated_admin_client.delete(f"/admin/tickets/{test_ticket.id}")
    assert deleted.status_code == 200


def test_normal_user_cannot_adminenticate(authenticated_user_client):
    assert authenticated_user_client.get("/admin/dashboard").status_code == 403
    assert authenticated_user_client.get("/admin/users").status_code == 403
    assert authenticated_user_client.get("/admin/tickets").status_code == 403
    assert authenticated_user_client.patch("/admin/tickets/1", json={"status": "Resolved"}).status_code in {403, 404}
