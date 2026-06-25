from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserRead, Token, LoginRequest
from app.api.dependencies import get_current_active_user, require_permission
from app.models.user import User

router = APIRouter()


@router.post("/register", response_model=UserRead, status_code=201)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("user:create")),
):
    """ثبت‌نام کاربر جدید - فقط ادمین"""
    service = AuthService(db)
    return await service.register_user(user_data)


@router.post("/register/first-admin", response_model=UserRead, status_code=201)
async def register_first_admin(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """ثبت‌نام اولین ادمین - بدون احراز هویت"""
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(db)
    all_users = await user_repo.get_all()
    if all_users:
        raise HTTPException(
            status_code=403,
            detail="ادمین قبلاً ثبت‌نام کرده است"
        )
    from app.schemas.user import UserRole
    user_data.role = UserRole.ADMIN
    service = AuthService(db)
    return await service.register_user(user_data)


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """ورود به سیستم"""
    service = AuthService(db)
    user = await service.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="نام کاربری یا رمز عبور اشتباه است",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = await service.create_token(user)
    return Token(access_token=token)


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_active_user)):
    """اطلاعات کاربر جاری"""
    return current_user