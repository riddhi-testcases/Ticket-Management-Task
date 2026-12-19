from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from auth import (
    get_current_admin,
    get_current_normal_user,
    get_current_user,
    hash_password,
    verify_password,
)
from cache import (
    get_cached_tickets,
    invalidate_user_ticket_cache,
    set_cached_tickets,
)
from config import get_settings
from database import get_db, init_db
from logging_config import configure_logging
from models import SupportTicket, User
from crud import get_ticket_for_access, invalidate_ticket_cache, update_ticket_timestamp
from schemas import (
    AdministratorDashboardResponse,
    AdministratorTicketPatch,
    AdministratorTicketResponse,
    LoginRequest,
    RegistrationRequest,
    TicketCreate,
    TicketPatch,
    TicketResponse,
    TicketUpdate,
    UserDashboardResponse,
    UserResponse,
)


settings = get_settings()
logger = configure_logging()

app = FastAPI(
    title="Online Support Ticket Management System",
    description="Session-based REST API for customer support tickets.",
    version="1.0.0",
)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie=settings.session_cookie_name,
    same_site="lax",
    https_only=False,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning("Validation failure | path=%s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": jsonable_encoder(exc.errors())},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        logger.warning("Unauthorized access | path=%s", request.url.path)
    elif exc.status_code == 403:
        logger.warning("Forbidden access | path=%s", request.url.path)
    elif exc.status_code == 404:
        logger.warning("Ticket not found | path=%s", request.url.path)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.exception("Database failure | path=%s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected database error occurred"},
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.exception("Unexpected exception | path=%s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred"},
    )


@app.on_event("startup")
def startup():
    init_db()


@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["Authentication"])
def register(payload: RegistrationRequest, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(func.lower(User.email) == payload.email.lower()))
    if existing:
        logger.warning("Duplicate registration attempt | email=%s", payload.email)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(
        name=payload.name,
        email=payload.email.lower(),
        password=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during registration")
        raise

    logger.info("Successful registration | user_id=%s", user.id)
    return user


@app.post("/login", tags=["Authentication"])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(func.lower(User.email) == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.password) or not user.is_active:
        logger.warning("Failed login | email=%s", payload.email)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    request.session.clear()
    request.session["user_id"] = user.id
    request.session["role"] = user.role
    logger.info("Successful login | user_id=%s", user.id)
    return {"detail": "Login successful", "user_id": user.id, "role": user.role}


@app.post("/logout", tags=["Authentication"])
def logout(request: Request, current_user: User = Depends(get_current_user)):
    request.session.clear()
    logger.info("Logout | user_id=%s", current_user.id)
    return {"detail": "Logout successful"}


@app.get("/dashboard", response_model=UserDashboardResponse, tags=["Dashboards"])
def user_dashboard(
    current_user: User = Depends(get_current_normal_user),
    db: Session = Depends(get_db),
):
    tickets = db.scalars(
        select(SupportTicket)
        .where(SupportTicket.user_id == current_user.id)
        .order_by(SupportTicket.created_at.desc())
    ).all()
    logger.info("User dashboard | user_id=%s", current_user.id)
    status_counts = {
        "Open": sum(ticket.status == "Open" for ticket in tickets),
        "In Progress": sum(ticket.status == "In Progress" for ticket in tickets),
        "Resolved": sum(ticket.status == "Resolved" for ticket in tickets),
    }
    return {
        "welcome_message": f"Welcome, {current_user.name}",
        "user_id": current_user.id,
        "user_name": current_user.name,
        "total_tickets": len(tickets),
        "open_tickets": status_counts["Open"],
        "in_progress_tickets": status_counts["In Progress"],
        "resolved_tickets": status_counts["Resolved"],
        "recent_tickets": tickets[:5],
    }


@app.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED, tags=["Tickets"])
def create_ticket(
    payload: TicketCreate,
    current_user: User = Depends(get_current_normal_user),
    db: Session = Depends(get_db),
):
    now = datetime.utcnow()
    ticket = SupportTicket(
        title=payload.title,
        description=payload.description,
        category=payload.category,
        priority=payload.priority,
        status="Open",
        created_at=now,
        updated_at=now,
        user_id=current_user.id,
    )
    db.add(ticket)
    try:
        db.commit()
        db.refresh(ticket)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during ticket creation | user_id=%s", current_user.id)
        raise

    invalidate_user_ticket_cache(current_user.id)
    logger.info("Ticket creation | ticket_id=%s | user_id=%s", ticket.id, current_user.id)
    return ticket


@app.get("/tickets", response_model=list[TicketResponse], tags=["Tickets"])
def retrieve_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        tickets = db.scalars(select(SupportTicket).order_by(SupportTicket.created_at.desc())).all()
        logger.info("Ticket retrieval | administrator_id=%s", current_user.id)
        return tickets

    cached = get_cached_tickets(current_user.id)
    if cached is not None:
        logger.info("Ticket retrieval cache hit | user_id=%s", current_user.id)
        return cached

    tickets = db.scalars(
        select(SupportTicket)
        .where(SupportTicket.user_id == current_user.id)
        .order_by(SupportTicket.created_at.desc())
    ).all()
    serializable = [TicketResponse.model_validate(ticket).model_dump(mode="json") for ticket in tickets]
    set_cached_tickets(current_user.id, serializable)
    logger.info("Ticket retrieval | user_id=%s", current_user.id)
    return serializable


@app.get("/tickets/{ticket_id}", response_model=TicketResponse, tags=["Tickets"])
def retrieve_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = get_ticket_for_access(db, ticket_id, current_user)
    logger.info("Ticket retrieval | ticket_id=%s | user_id=%s", ticket.id, current_user.id)
    return ticket


@app.put("/tickets/{ticket_id}", response_model=TicketResponse, tags=["Tickets"])
def put_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = get_ticket_for_access(db, ticket_id, current_user)
    ticket.title = payload.title
    ticket.description = payload.description
    ticket.category = payload.category
    ticket.priority = payload.priority
    update_ticket_timestamp(ticket)
    try:
        db.commit()
        db.refresh(ticket)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during ticket PUT | ticket_id=%s", ticket_id)
        raise

    invalidate_ticket_cache(ticket)
    logger.info("Ticket update PUT | ticket_id=%s | user_id=%s", ticket.id, current_user.id)
    return ticket


@app.patch("/tickets/{ticket_id}", response_model=TicketResponse, tags=["Tickets"])
def patch_ticket(
    ticket_id: int,
    payload: TicketPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = get_ticket_for_access(db, ticket_id, current_user)
    for field_name in payload.model_fields_set:
        setattr(ticket, field_name, getattr(payload, field_name))
    update_ticket_timestamp(ticket)
    try:
        db.commit()
        db.refresh(ticket)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during ticket PATCH | ticket_id=%s", ticket_id)
        raise

    invalidate_ticket_cache(ticket)
    logger.info("Ticket update PATCH | ticket_id=%s | user_id=%s", ticket.id, current_user.id)
    return ticket


@app.delete("/tickets/{ticket_id}", tags=["Tickets"])
def delete_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = get_ticket_for_access(db, ticket_id, current_user)
    owner_id = ticket.user_id
    db.delete(ticket)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during ticket deletion | ticket_id=%s", ticket_id)
        raise

    invalidate_user_ticket_cache(owner_id)
    logger.info("Ticket deletion | ticket_id=%s | user_id=%s", ticket_id, current_user.id)
    return {"detail": "Ticket deleted successfully"}


@app.get("/admin/dashboard", response_model=AdministratorDashboardResponse, tags=["Administrator"])
def administrator_dashboard(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_users = db.scalar(select(func.count(User.id))) or 0
    total_tickets = db.scalar(select(func.count(SupportTicket.id))) or 0
    open_tickets = db.scalar(
        select(func.count(SupportTicket.id)).where(SupportTicket.status == "Open")
    ) or 0
    in_progress_tickets = db.scalar(
        select(func.count(SupportTicket.id)).where(SupportTicket.status == "In Progress")
    ) or 0
    resolved_tickets = db.scalar(
        select(func.count(SupportTicket.id)).where(SupportTicket.status == "Resolved")
    ) or 0
    closed_tickets = db.scalar(
        select(func.count(SupportTicket.id)).where(SupportTicket.status == "Closed")
    ) or 0
    logger.info(
        "Administrator activity | action=view_dashboard | administrator_id=%s",
        current_admin.id,
    )
    return {
        "total_users": total_users,
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "in_progress_tickets": in_progress_tickets,
        "resolved_tickets": resolved_tickets,
        "closed_tickets": closed_tickets,
    }


@app.get("/admin/users", response_model=list[UserResponse], tags=["Administrator"])
def administrator_users(
    _current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    users = db.scalars(select(User).order_by(User.id)).all()
    logger.info("Administrator activity | action=list_users")
    return users


@app.get("/admin/tickets", response_model=list[AdministratorTicketResponse], tags=["Administrator"])
def administrator_tickets(
    _current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    tickets = db.scalars(select(SupportTicket).order_by(SupportTicket.created_at.desc())).all()
    logger.info("Administrator activity | action=list_tickets")
    return tickets


@app.patch(
    "/admin/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Administrator"],
)
def administrator_update_ticket(
    ticket_id: int,
    payload: AdministratorTicketPatch,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    ticket = db.get(SupportTicket, ticket_id)
    if ticket is None:
        logger.warning("Ticket not found | ticket_id=%s", ticket_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if "status" in payload.model_fields_set:
        ticket.status = payload.status
    if "priority" in payload.model_fields_set:
        ticket.priority = payload.priority
    update_ticket_timestamp(ticket)
    try:
        db.commit()
        db.refresh(ticket)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during administrator ticket update | ticket_id=%s", ticket_id)
        raise

    invalidate_ticket_cache(ticket)
    logger.info(
        "Administrator activity | action=update_ticket | administrator_id=%s | ticket_id=%s",
        current_admin.id,
        ticket.id,
    )
    return ticket


@app.delete("/admin/tickets/{ticket_id}", tags=["Administrator"])
def administrator_delete_ticket(
    ticket_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    ticket = db.get(SupportTicket, ticket_id)
    if ticket is None:
        logger.warning("Ticket not found | ticket_id=%s", ticket_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    owner_id = ticket.user_id
    db.delete(ticket)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure during administrator ticket deletion | ticket_id=%s", ticket_id)
        raise

    invalidate_user_ticket_cache(owner_id)
    logger.info(
        "Administrator activity | action=delete_ticket | administrator_id=%s | ticket_id=%s",
        current_admin.id,
        ticket_id,
    )
    return {"detail": "Ticket deleted successfully"}
