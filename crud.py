from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from cache import invalidate_user_ticket_cache
from models import SupportTicket, User


def get_ticket_for_access(db: Session, ticket_id: int, current_user: User) -> SupportTicket:
    ticket = db.get(SupportTicket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    if current_user.role != "admin" and ticket.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource",
        )
    return ticket


def update_ticket_timestamp(ticket: SupportTicket) -> None:
    ticket.updated_at = datetime.utcnow()


def invalidate_ticket_cache(ticket: SupportTicket) -> None:
    invalidate_user_ticket_cache(ticket.user_id)
