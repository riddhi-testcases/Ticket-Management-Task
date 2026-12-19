# Testing Guide

Run the complete suite:

```powershell
pytest -v
```

Run individual files:

```powershell
pytest -v tests/test_auth.py
pytest -v tests/test_tickets.py
pytest -v tests/test_dashboard.py
pytest -v tests/test_admin.py
pytest -v tests/test_negative_scenarios.py
pytest -v tests/test_exceptions.py
pytest -v tests/test_mocking.py
pytest -v tests/test_cache.py
```

Generate JUnit evidence:

```powershell
pytest -v --junitxml=Submission/Pytest_Results/pytest-results.xml
```

Request-level tests use an isolated in-memory SQLite database created in `tests/conftest.py` and override `get_db`. The test fixture disables the application startup database initializer while TestClient runs, so tests do not initialize or perform CRUD against the configured application database.

Tests for E01–E06 use mocked dependencies and controlled exceptions, while leaving the application's file logger enabled. They assert a safe HTTP 500 response and inspect the new log content for an ERROR-level event. E01 and E02 inject `SQLAlchemyError` into mocked database operations; the other scenarios inject controlled `RuntimeError` failures. No real application data is altered. MagicMock tests in `test_mocking.py` remain separate and replace only their relevant dependencies. The suite also includes exact tests for missing registration name, missing ticket title, invalid PATCH category, and ticket-list cache invalidation after mutations.
