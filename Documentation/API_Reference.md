# API Reference

All protected endpoints require a valid session cookie.

| Method | Path | Authentication | Role | Request | Success |
|---|---|---|---|---|---|
| POST | `/register` | No | Public | `RegistrationRequest` | 201 |
| POST | `/login` | No | Public | `LoginRequest` | 200 |
| POST | `/logout` | Yes | User/Admin | None | 200 |
| GET | `/dashboard` | Yes | User | None | 200 |
| POST | `/tickets` | Yes | User | `TicketCreate` | 201 |
| GET | `/tickets` | Yes | User/Admin | None | 200 |
| GET | `/tickets/{ticket_id}` | Yes | Owner/Admin | None | 200 |
| PUT | `/tickets/{ticket_id}` | Yes | Owner/Admin | `TicketUpdate` | 200 |
| PATCH | `/tickets/{ticket_id}` | Yes | Owner/Admin | `TicketPatch` | 200 |
| DELETE | `/tickets/{ticket_id}` | Yes | Owner/Admin | None | 200 |
| GET | `/admin/dashboard` | Yes | Admin | None | 200 |
| GET | `/admin/users` | Yes | Admin | None | 200 |
| GET | `/admin/tickets` | Yes | Admin | None | 200 |
| PATCH | `/admin/tickets/{ticket_id}` | Yes | Admin | `AdministratorTicketPatch` | 200 |
| DELETE | `/admin/tickets/{ticket_id}` | Yes | Admin | None | 200 |

Errors use 401 for unauthenticated access, 403 for authorization failures, 404 for missing tickets, 409 for duplicate email, 422 for validation errors, and 500 for controlled server failures.
