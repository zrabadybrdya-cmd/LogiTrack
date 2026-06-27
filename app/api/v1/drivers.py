from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.driver_service import DriverService
from app.models.user import User
from app.schemas.driver import DriverCreate, DriverRead, DriverUpdate
from app.api.dependencies import require_permission

router = APIRouter()

def driver_to_dict(d): return {"id": d.id, "user_id": d.user_id, "vehicle_capacity": d.vehicle_capacity, "current_load": d.current_load, "is_available": d.is_available, "current_location": d.current_location, "remaining_capacity": d.remaining_capacity, "created_at": d.created_at}

@router.post(
    "/", response_model=DriverRead, status_code=201, 
    summary="🚗 ثبت پروفایل راننده جدید",
    description="ابتدا باید از بخش احراز هویت یک اکانت کاربری با نقش Driver بسازید، سپس در این بخش برای آن اکانت، مشخصات ماشین و ظرفیت بار (کیلوگرم) را تعریف کنید."
)
async def create_driver(data: DriverCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("driver:create"))):
    return DriverRead(**driver_to_dict(await DriverService(db).create_driver(data)))

@router.get(
    "/", response_model=List[DriverRead], 
    summary="👥 مشاهده لیست تمام رانندگان",
    description="دریافت لیست کل ناوگان حمل و نقل به همراه ظرفیت فعلی، میزان بار در حال حمل و وضعیت در دسترس بودن آن‌ها."
)
async def list_drivers(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("driver:read"))):
    return [DriverRead(**driver_to_dict(d)) for d in await DriverService(db).get_all_drivers()]

@router.get(
    "/available", response_model=List[DriverRead], 
    summary="🟢 مشاهده رانندگان آزاد و در دسترس",
    description="فیلتر کردن رانندگانی که در حال حاضر شیفت هستند و هنوز ظرفیت خالی برای دریافت مرسوله جدید دارند."
)
async def list_available_drivers(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("driver:read"))):
    return [DriverRead(**driver_to_dict(d)) for d in await DriverService(db).get_available_drivers()]

@router.get(
    "/{driver_id}", response_model=DriverRead, 
    summary="🔍 بررسی وضعیت یک راننده خاص",
    description="با وارد کردن شناسه (ID) راننده، می‌توانید موقعیت مکانی و میزان بار فعلی ماشین او را بررسی کنید."
)
async def get_driver(driver_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("driver:read"))):
    return DriverRead(**driver_to_dict(await DriverService(db).get_driver(driver_id)))

@router.patch(
    "/{driver_id}", response_model=DriverRead, 
    summary="⚙️ ویرایش اطلاعات یا موقعیت راننده",
    description="راننده می‌تواند موقعیت مکانی خود را آپدیت کند یا ادمین می‌تواند ظرفیت خودروی او را در سیستم تغییر دهد."
)
async def update_driver(driver_id: int, data: DriverUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("driver:update"))):
    return DriverRead(**driver_to_dict(await DriverService(db).update_driver(driver_id, data)))