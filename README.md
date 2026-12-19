# Online Support Ticket Management System

A complete FastAPI REST API for registering users, authenticating sessions, managing support tickets, and administering ticket queues.

## Objectives

- Provide secure session-based authentication.
- Separate normal-user and administrator permissions.
- Store tickets and users in SQLite using SQLAlchemy.
- Validate API requests with Pydantic.
- Provide Swagger UI, caching, logging, tests, and submission evidence guides.

## Technologies

Python, FastAPI, Starlette SessionMiddleware, SQLite, SQLAlchemy, Pydantic, Passlib/Bcrypt, Python logging, a dictionary cache, Pytest, TestClient, and unittest.mock.MagicMock.

## Project structure

```text
SupportTicketManagement/
|-- main.py, auth.py, crud.py, database.py, models.py, schemas.py
|-- cache.py, config.py, logging_config.py, seed_admin.py
|-- tests/
|-- Documentation/
|-- Submission/
|   |-- Swagger_Screenshots/
|   |-- Pytest_Results/
|   |-- Logs/
|   `-- Scenario_Traceability/
|-- logs/
|-- requirements.txt
`-- README.md
```

`User` has a one-to-many relationship with `SupportTicket`; each ticket references its owner through `support_tickets.user_id`.

## Setup on Windows PowerShell

```powershell
cd "C:\Users\KIIT\Desktop\Assignment 6\SupportTicketManagement"
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a strong `SESSION_SECRET` and real administrator credentials in `.env`. `.env` is not committed.

## Database initialization

The SQLite database is initialized during application startup:

```powershell
uvicorn main:app --reload
```

Swagger is available at <http://127.0.0.1:8000/docs>.

## Administrator setup

Configure `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `ADMIN_NAME` in `.env`, then run:

```powershell
python seed_admin.py
```

The script does not create duplicates and never creates administrators through public registration.

## API use

1. Register with `POST /register`.
2. Log in with `POST /login`.
3. The server stores `user_id` and `role` in a signed session cookie.
4. Use Swagger's Execute button to send session-cookie requests.
5. Log out with `POST /logout`.

Normal users can create, view, update, and delete only their own tickets. Administrators can view all tickets and users and perform all administrative updates/deletes.

## Security and session cookies

SessionMiddleware signs the session cookie. Local HTTP development uses `https_only=false`; production must use HTTPS and enable HTTPS-only cookies, with a strong `SESSION_SECRET`.

Passwords are hashed with bcrypt. Password hashes are never returned or logged.

## Caching

The in-memory dictionary cache is keyed by normal-user ID. Entries expire after `CACHE_TTL_SECONDS` and are invalidated after ticket create, update, PATCH, delete, administrator update, or administrator deletion.

## Logging

Actual application events are written to `logs/application.log`. The format includes timestamp, level, logger name, and message. Passwords, hashes, and session secrets are not logged.

## Tests

```powershell
pytest -v
pytest -v tests/test_auth.py
pytest -v tests/test_tickets.py
pytest -v tests/test_mocking.py
pytest -v tests/test_exceptions.py
pytest --junitxml=Submission/Pytest_Results/pytest-results.xml
```

Tests use an isolated in-memory SQLite database and FastAPI dependency overrides. The test fixture disables application database initialization during TestClient startup, so the suite does not access `support_tickets.db`.

## Swagger and screenshot evidence

Screenshot folders are under `Submission/Swagger_Screenshots`. Screenshots must be captured from actual Swagger requests and show the executed response. Use browser developer tools Network/Storage views to verify session-cookie handling when required.

## Traceability

`Submission/Scenario_Traceability/traceability.csv` maps all P01–P17, N01–N18, and E01–E06 scenarios to their screenshots, tests, and log events. N08 uses an authenticated cross-user request and expects 403. E01–E06 use controlled mocked failures; tests assert safe responses and actual ERROR entries in `logs/application.log`, without corrupting real application data. Review each row's notes for any evidence that still needs a fresh manual capture.

## Error reference

- 401: authentication required or invalid credentials
- 403: authenticated but not permitted
- 404: ticket not found
- 409: duplicate email
- 422: Pydantic validation failure
- 500: unexpected server/database failure

## Submission checklist

- Run all tests.
- Start the application and verify `/docs`.
- Seed an administrator.
- Execute positive, negative, and exception checks.
- Inspect `logs/application.log`.
- Review every traceability row and recapture any screenshots marked stale.
- Do not include `.env`, `venv/`, local database files, or cache folders in the submission archive.
