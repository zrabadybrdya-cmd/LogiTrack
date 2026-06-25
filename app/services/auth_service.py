from datetime import timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repository import UserRepository
from app.models.user import User
from app.schemas.user import UserCreate, TokenData
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.exceptions import NotFoundError, DuplicateError
from app.config import settings


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def register_user(self, user_data: UserCreate) -> User:
        existing = await self.user_repo.get_by_username(user_data.username)
        if existing:
            raise DuplicateError("کاربر با این نام کاربری")

        existing_email = await self.user_repo.get_by_email(user_data.email)
        if existing_email:
            raise DuplicateError("کاربر با این ایمیل")

        user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=get_password_hash(user_data.password),
            role=user_data.role.value,
        )
        return await self.user_repo.create(user)

    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        user = await self.user_repo.get_by_username(username)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        return user

    async def create_token(self, user: User) -> str:
        data = {
            "sub": str(user.id),
            "username": user.username,
            "role": user.role,
        }
        return create_access_token(
            data, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )

    async def get_user_by_id(self, user_id: int) -> User:
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("کاربر", user_id)
        return user
    