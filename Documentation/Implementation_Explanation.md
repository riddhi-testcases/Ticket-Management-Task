# Implementation Explanation

## FastAPI lifecycle

A request enters a FastAPI route, Pydantic validates the body, dependencies obtain the database session or authenticated user, and SQLAlchemy performs database operations. The route returns a Pydantic response model.

## Database

`database.py` creates the SQLite engine, foreign-key pragma, session factory, and declarative base. `models.py` defines exactly two tables: `users` and `support_tickets`. A user has many tickets; each ticket has one owner through `user_id`.

## Authentication

`SessionMiddleware` signs a cookie containing `user_id` and `role`. Passwords are bcrypt hashes. Login verifies the hash and stores the session; logout clears the complete session.

## Authorization

Dependencies return 401 for missing or inactive accounts and 403 for invalid roles. Ticket helpers allow owners and administrators while consistently rejecting cross-user access with 403.

## CRUD and timestamps

Ticket creation sets `Open` and timestamps. PUT replaces editable fields, PATCH changes only `model_fields_set` fields, and every update changes `updated_at`.

## Caching

Normal-user ticket lists are stored under `tickets:user:<id>`. The cache has a TTL and is invalidated on ticket mutations and administrator operations.

## Logging and exceptions

Python logging writes to `logs/application.log`. Handlers return safe error responses. Database and unexpected exceptions are logged as ERROR without exposing internals.

## Testing

Pytest and TestClient exercise real routes against an isolated database. MagicMock tests replace dependencies only for controlled success, missing-resource, creation, and exception scenarios.
