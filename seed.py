from sqlalchemy import select
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User, UserRole


def seed_admin() -> None:
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.email == "admin@shoplite.local"))
        if existing:
            print("Admin already exists.")
            return
        admin = User(
            email="admin@shoplite.local",
            hashed_password=hash_password("Admin1234!"),
            full_name="ShopLite Admin",
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print("Created admin: admin@shoplite.local / Admin1234!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_admin()