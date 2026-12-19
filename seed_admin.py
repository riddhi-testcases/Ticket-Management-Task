from sqlalchemy import select

from auth import hash_password
from config import get_settings
from database import init_db, SessionLocal
from models import User


def seed_admin() -> None:
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password:
        print("Administrator setup requires ADMIN_EMAIL and ADMIN_PASSWORD in .env.")
        return
    init_db()
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
        if existing:
            print("Administrator already exists. No changes made.")
            return

        admin = User(
            name=settings.admin_name,
            email=settings.admin_email.lower(),
            password=hash_password(settings.admin_password),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print("Administrator account created successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_admin()
