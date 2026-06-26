from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserRead, Token, LoginRequest
from app.api.dependencies import get_current_active_user, require_permission
from app.models.user import User

router = APIRouter()


@router.post(
    "/register", 
    response_model=UserRead, 
    status_code=201,
    summary="👥 ساخت اکانت کارمند جدید (توسط ادمین)",
    description="رئیس سیستم (ادمین) از این بخش می‌تواند برای مدیران انبار، راننده‌ها یا ادمین‌های جدید اکانت بسازد."
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("user:create")),
):
    service = AuthService(db)
    return await service.register_user(user_data)


@router.post(
    "/register/first-admin", 
    response_model=UserRead, 
    status_code=201,
    summary="👑 ثبت‌نام اولین رئیس (فقط یک‌بار کار می‌کند)",
    description="این دکمه فقط زمانی کار می‌کند که دیتابیس کاملاً خالی باشد. با این دکمه اولین ادمین سیستم ساخته می‌شود و پس از آن برای همیشه قفل خواهد شد."
)
async def register_first_admin(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(db)
    all_users = await user_repo.get_all()
    if all_users:
        raise HTTPException(
            status_code=403,
            detail="ادمین قبلاً ثبت‌نام کرده است و این مسیر قفل می‌باشد."
        )
    from app.schemas.user import UserRole
    user_data.role = UserRole.ADMIN
    service = AuthService(db)
    return await service.register_user(user_data)


@router.post(
    "/login", 
    response_model=Token,
    summary="🔐 ورود به سیستم (دریافت کلید)",
    description="با وارد کردن نام کاربری و رمز عبور، کلید ورود به سیستم را دریافت کنید."
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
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


@router.get(
    "/me", 
    response_model=UserRead,
    summary="👤 مشاهده اطلاعات پروفایل من",
    description="بررسی اینکه در حال حاضر با چه اکانتی و چه سطح دسترسی وارد سیستم شده‌اید."
)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user