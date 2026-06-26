from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.order_service import OrderService
from app.models.user import User
from app.schemas.order import OrderCreate, OrderRead, OrderUpdate
from app.api.dependencies import require_permission

router = APIRouter()

@router.post("/", response_model=OrderRead, status_code=201, 
             summary="🛒 ثبت سفارش هوشمند (مغز سیستم)",
             description="مهمترین بخش سیستم! شما فقط سفارش را ثبت می‌کنید؛ سیستم خودش موجودی را از انبار کسر کرده و بسته را اتوماتیک به راننده‌ای که جا دارد تخصیص می‌دهد.")
async def create_order(data: OrderCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("order:create"))):
    return await OrderService(db).create_order(data)

@router.get("/", response_model=List[OrderRead], 
            summary="🧾 مشاهده تاریخچه تمام سفارشات",
            description="نمایش لیست تمامی سفارشات از روز اول تا کنون با ذکر نام راننده، وضعیت تحویل و آدرس مقصد.")
async def list_orders(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("order:read"))):
    return await OrderService(db).get_all_orders()

@router.get("/pending", response_model=List[OrderRead], 
            summary="⏳ سفارشات در انتظار (تلنبار شده)",
            description="نمایش سفارشاتی که ثبت شده‌اند اما به دلیل کمبود راننده یا دلایل دیگر، هنوز به کسی تخصیص داده نشده‌اند.")
async def list_pending_orders(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("order:read"))):
    return await OrderService(db).get_pending_orders()

@router.get("/{order_id}", response_model=OrderRead, 
            summary="🔍 پیگیری وضعیت یک سفارش (کد رهگیری)",
            description="مدیر یا پشتیبانی می‌تواند با وارد کردن ID سفارش، ببیند بسته الان دست کدام راننده است و در چه وضعیتی قرار دارد.")
async def get_order(order_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("order:read"))):
    return await OrderService(db).get_order(order_id)

@router.patch("/{order_id}/status", response_model=OrderRead, 
              summary="🔄 آپدیت وضعیت مرسوله (توسط راننده)",
              description="وقتی راننده بسته را به مقصد رساند، از این بخش وضعیت را به Delivered (تحویل داده شد) تغییر می‌دهد تا ظرفیت ماشینش آزاد شود.")
async def update_order_status(order_id: int, data: OrderUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("order:update"))):
    return await OrderService(db).update_order_status(order_id, data.status)

@router.post("/{order_id}/assign-driver/{driver_id}", response_model=OrderRead, 
             summary="🤝 تخصیص دستی راننده (مدیریتی)",
             description="اگر مدیر بخواهد هوش مصنوعی سیستم را دور بزند، با این دکمه می‌تواند به صورت دستی یک راننده خاص را مجبور کند که این سفارش را ببرد!")
async def assign_driver(order_id: int, driver_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("order:assign"))):
    return await OrderService(db).assign_driver_manually(order_id, driver_id)