from sqlalchemy.orm import Session
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepository
from app.schemas.auth import TokenResponse, UserRegister


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def register(self, payload: UserRegister) -> User:
        if self.repo.get_by_email(payload.email):
            raise ConflictError("Email is already registered.")
        user = User(
            email=payload.email,
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
            role=UserRole.CUSTOMER,  # Always customer on registration
            is_active=True,
        )
        self.repo.create(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.repo.get_by_email(email)
        if not user or not user.is_active or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password.")
        return TokenResponse(access_token=create_access_token(user.id))