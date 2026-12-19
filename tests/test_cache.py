import time

import cache


def test_cache_miss_and_hit():
    cache._cache.clear()
    assert cache.get_cached_tickets(101) is None
    cache.set_cached_tickets(101, [{"id": 1}])
    assert cache.get_cached_tickets(101) == [{"id": 1}]


def test_cache_expiry():
    cache._cache.clear()
    cache._ttl_seconds = 1
    cache.set_cached_tickets(102, [{"id": 2}])
    time.sleep(1.05)
    assert cache.get_cached_tickets(102) is None
    cache._ttl_seconds = cache.get_settings().cache_ttl_seconds


def test_cache_user_isolation_and_invalidation():
    cache._cache.clear()
    cache.set_cached_tickets(1, [{"id": 1}])
    cache.set_cached_tickets(2, [{"id": 2}])
    assert cache.get_cached_tickets(1) == [{"id": 1}]
    assert cache.get_cached_tickets(2) == [{"id": 2}]
    cache.invalidate_user_ticket_cache(1)
    assert cache.get_cached_tickets(1) is None


def test_ticket_mutations_invalidate_user_ticket_list(authenticated_user_client, test_ticket):
    client = authenticated_user_client
    initial = client.get("/tickets")
    assert initial.status_code == 200
    assert [ticket["id"] for ticket in initial.json()] == [test_ticket.id]

    created = client.post(
        "/tickets",
        json={
            "title": "Cache invalidation",
            "description": "Verify cached ticket lists refresh",
            "category": "General",
            "priority": "Low",
        },
    )
    assert created.status_code == 201
    created_id = created.json()["id"]
    after_create = client.get("/tickets")
    assert {ticket["id"] for ticket in after_create.json()} == {test_ticket.id, created_id}

    patched = client.patch(f"/tickets/{test_ticket.id}", json={"priority": "High"})
    assert patched.status_code == 200
    after_update = client.get("/tickets")
    updated_ticket = next(ticket for ticket in after_update.json() if ticket["id"] == test_ticket.id)
    assert updated_ticket["priority"] == "High"

    deleted = client.delete(f"/tickets/{created_id}")
    assert deleted.status_code == 200
    after_delete = client.get("/tickets")
    assert [ticket["id"] for ticket in after_delete.json()] == [test_ticket.id]


def test_administrator_update_invalidates_owner_ticket_list(
    authenticated_user_client,
    administrator,
    normal_user,
    test_ticket,
):
    client = authenticated_user_client
    initial = client.get("/tickets")
    assert initial.status_code == 200

    client.post("/logout")
    admin_login = client.post(
        "/login",
        json={"email": administrator.email, "password": "AdminPassword123"},
    )
    assert admin_login.status_code == 200
    update = client.patch(
        f"/admin/tickets/{test_ticket.id}",
        json={"status": "Resolved"},
    )
    assert update.status_code == 200

    client.post("/logout")
    user_login = client.post(
        "/login",
        json={"email": normal_user.email, "password": "Password123"},
    )
    assert user_login.status_code == 200
    refreshed = client.get("/tickets")
    assert refreshed.status_code == 200
    assert refreshed.json()[0]["status"] == "Resolved"
