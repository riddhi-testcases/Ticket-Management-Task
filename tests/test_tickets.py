def valid_ticket():
    return {
        "title": "Cannot log in",
        "description": "Login page returns an error",
        "category": "Technical",
        "priority": "High",
    }


def test_create_and_retrieve_ticket(authenticated_user_client):
    created = authenticated_user_client.post("/tickets", json=valid_ticket())
    assert created.status_code == 201
    ticket = created.json()
    assert ticket["status"] == "Open"

    listed = authenticated_user_client.get("/tickets")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == ticket["id"]

    individual = authenticated_user_client.get(f"/tickets/{ticket['id']}")
    assert individual.status_code == 200
    assert individual.json()["title"] == valid_ticket()["title"]


def test_put_patch_delete_ticket(authenticated_user_client):
    created = authenticated_user_client.post("/tickets", json=valid_ticket())
    ticket_id = created.json()["id"]

    updated = authenticated_user_client.put(
        f"/tickets/{ticket_id}",
        json={
            "title": "Updated title",
            "description": "Updated description",
            "category": "Billing",
            "priority": "Low",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated title"

    patched = authenticated_user_client.patch(
        f"/tickets/{ticket_id}",
        json={"priority": "Medium"},
    )
    assert patched.status_code == 200
    assert patched.json()["priority"] == "Medium"
    assert patched.json()["category"] == "Billing"

    deleted = authenticated_user_client.delete(f"/tickets/{ticket_id}")
    assert deleted.status_code == 200
    assert authenticated_user_client.get(f"/tickets/{ticket_id}").status_code == 404


def test_unauthenticated_ticket_access(test_app):
    assert test_app.post("/tickets", json=valid_ticket()).status_code == 401
    assert test_app.get("/tickets").status_code == 401


def test_cross_user_access(authenticated_user_client, second_user, db_session, test_ticket):
    test_app = authenticated_user_client
    test_app.post("/logout")
    test_app.post(
        "/login",
        json={"email": second_user.email, "password": "Password123"},
    )
    assert test_app.get(f"/tickets/{test_ticket.id}").status_code == 403
    assert test_app.put(
        f"/tickets/{test_ticket.id}",
        json={
            "title": "Other",
            "description": "Other",
            "category": "General",
            "priority": "Low",
        },
    ).status_code == 403
    assert test_app.patch(
        f"/tickets/{test_ticket.id}",
        json={"title": "Other"},
    ).status_code == 403
    assert test_app.delete(f"/tickets/{test_ticket.id}").status_code == 403


def test_ticket_validation(authenticated_user_client):
    invalid_payloads = [
        {"title": "", "description": "Description", "category": "Technical", "priority": "Low"},
        {"title": "Title", "description": "", "category": "Technical", "priority": "Low"},
        {"title": "Title", "description": "Description", "category": "Invalid", "priority": "Low"},
        {"title": "Title", "description": "Description", "category": "Technical", "priority": "Urgent"},
    ]
    for payload in invalid_payloads:
        assert authenticated_user_client.post("/tickets", json=payload).status_code == 422

    assert authenticated_user_client.patch("/tickets/1", json={}).status_code in {404, 422}


def test_create_ticket_without_title(authenticated_user_client):
    response = authenticated_user_client.post(
        "/tickets",
        json={
            "description": "A ticket without a title",
            "category": "Technical",
            "priority": "Low",
        },
    )
    assert response.status_code == 422


def test_patch_ticket_with_invalid_category(authenticated_user_client, test_ticket):
    response = authenticated_user_client.patch(
        f"/tickets/{test_ticket.id}",
        json={"category": "Accounts"},
    )
    assert response.status_code == 422


def test_patch_ticket_rejects_null_values(authenticated_user_client, test_ticket):
    response = authenticated_user_client.patch(
        f"/tickets/{test_ticket.id}",
        json={"priority": None},
    )
    assert response.status_code == 422
