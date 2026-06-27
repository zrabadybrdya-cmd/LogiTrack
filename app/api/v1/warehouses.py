from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.repositories.warehouse_repository import WarehouseRepository
from app.models.warehouse import Warehouse
from app.models.user import User
from app.schemas.warehouse import WarehouseCreate, WarehouseRead, WarehouseUpdate
from app.api.dependencies import require_permission
from app.core.exceptions import NotFoundError

router = APIRouter()

@router.post("/", response_model=WarehouseRead, status_code=201, 
             summary="🏗️ ثبت انبار جدید", 
             description="مدیر سیستم می‌تواند انبارهای مختلفی را با آدرس و ظرفیت مشخص (به کیلوگرم یا تعداد) در این بخش تعریف کند.")
async def create_warehouse(data: WarehouseCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("warehouse:create"))):
    repo = WarehouseRepository(db)
    warehouse = Warehouse(name=data.name, location=data.location, capacity=data.capacity, manager_id=data.manager_id)
    return await repo.create(warehouse)

@router.get("/", response_model=List[WarehouseRead], 
            summary="📋 مشاهده لیست تمام انبارها",
            description="دریافت لیست تمامی انبارهایی که در حال حاضر فعال هستند به همراه نام مدیر هر انبار.")
async def list_warehouses(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("warehouse:read"))):
    return await WarehouseRepository(db).get_active_warehouses()

@router.get("/{warehouse_id}", response_model=WarehouseRead, 
            summary="🔍 مشاهده جزئیات یک انبار خاص",
            description="با وارد کردن آیدی (ID) انبار، اطلاعات دقیق آن از جمله آدرس و ظرفیت کل را مشاهده کنید.")
async def get_warehouse(warehouse_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("warehouse:read"))):
    warehouse = await WarehouseRepository(db).get_by_id(warehouse_id)
    if not warehouse: raise NotFoundError("انبار", warehouse_id)
    return warehouse

@router.patch("/{warehouse_id}", response_model=WarehouseRead, 
              summary="✏️ ویرایش اطلاعات انبار",
              description="تغییر آدرس، تغییر ظرفیت یا عوض کردن مدیر انبار.")
async def update_warehouse(warehouse_id: int, data: WarehouseUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("warehouse:update"))):
    repo = WarehouseRepository(db)
    warehouse = await repo.get_by_id(warehouse_id)
    if not warehouse: raise NotFoundError("انبار", warehouse_id)
    for field, value in data.model_dump(exclude_unset=True).items(): setattr(warehouse, field, value)
    await db.flush()
    await db.refresh(warehouse)
    return warehouse

@router.delete("/{warehouse_id}", status_code=204, 
               summary="❌ حذف (غیرفعال کردن) انبار",
               description="انبارها به طور کامل از دیتابیس پاک نمی‌شوند تا تاریخچه حفظ شود، بلکه فقط غیرفعال (غیرقابل استفاده) می‌شوند.")
async def delete_warehouse(warehouse_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("warehouse:delete"))):
    if not await WarehouseRepository(db).delete(warehouse_id): raise NotFoundError("انبار", warehouse_id)