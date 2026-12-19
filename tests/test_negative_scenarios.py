import pytest


def test_missing_and_invalid_resources(authenticated_user_client):
    assert authenticated_user_client.get("/tickets/999999").status_code == 404
    assert authenticated_user_client.put(
        "/tickets/999999",
        json={
            "title": "Missing",
            "description": "Missing",
            "category": "General",
            "priority": "Low",
        },
    ).status_code == 404
    assert authenticated_user_client.delete("/tickets/999999").status_code == 404


@pytest.mark.parametrize("invalid_id", ["abc", "-1", "0"])
def test_invalid_ticket_id(authenticated_user_client, invalid_id):
    assert authenticated_user_client.get(f"/tickets/{invalid_id}").status_code in {422, 404}


def test_empty_patch_and_invalid_admin_patch(authenticated_admin_client, test_ticket):
    assert authenticated_admin_client.patch(
        f"/admin/tickets/{test_ticket.id}",
        json={},
    ).status_code == 422
    assert authenticated_admin_client.patch(
        f"/admin/tickets/{test_ticket.id}",
        json={"status": "Unknown"},
    ).status_code == 422
    assert authenticated_admin_client.patch(
        f"/admin/tickets/{test_ticket.id}",
        json={"priority": None},
    ).status_code == 422
