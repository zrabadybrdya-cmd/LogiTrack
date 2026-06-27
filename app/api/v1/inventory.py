from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.inventory_service import InventoryService
from app.models.user import User
from app.schemas.inventory import InventoryRead, InventoryAdjust, InventorySetup
from app.api.dependencies import require_permission

router = APIRouter()
def inventory_to_dict(inv): return {"id": inv.id, "product_id": inv.product_id, "warehouse_id": inv.warehouse_id, "quantity": inv.quantity, "reserved_quantity": inv.reserved_quantity, "available_quantity": inv.available_quantity, "last_updated": inv.last_updated}

@router.post("/setup", response_model=InventoryRead, status_code=201, 
             summary="📥 شارژ اولیه انبار (قرار دادن کالا در انبار)",
             description="کالایی که قبلاً تعریف کرده‌اید را در این بخش به یک انبار مشخص اختصاص دهید و موجودی اولیه آن را تعیین کنید.")
async def setup_inventory(data: InventorySetup, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("inventory:update"))):
    return InventoryRead(**inventory_to_dict(await InventoryService(db).setup_inventory(data)))

@router.post("/adjust", response_model=InventoryRead, 
             summary="⚖️ تغییر دستی موجودی (ورود/خروج بار)",
             description="اگر بار جدیدی رسید موجودی را مثبت کنید، و اگر کالایی مرجوع یا خراب شد مقدار را منفی وارد کنید تا از انبار کسر شود.")
async def adjust_inventory(data: InventoryAdjust, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("inventory:adjust"))):
    return InventoryRead(**inventory_to_dict(await InventoryService(db).adjust_inventory(data)))

@router.get("/warehouse/{warehouse_id}", response_model=List[InventoryRead], 
            summary="🏢 قفسه‌های یک انبار (چه کالاهایی در این انبار داریم؟)",
            description="با وارد کردن آیدی انبار، لیست تمام کالاهای موجود در آن انبار و تعدادشان را ببینید.")
async def get_warehouse_inventory(warehouse_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("inventory:read"))):
    return [InventoryRead(**inventory_to_dict(i)) for i in await InventoryService(db).get_warehouse_inventory(warehouse_id)]

@router.get("/product/{product_id}", response_model=List[InventoryRead], 
            summary="📦 پخش‌شدگی کالا (این کالا تو کدوم انبارهاست؟)",
            description="یک کالا ممکن است در چند انبار مختلف موجود باشد. این دکمه نشان می‌دهد در هر انبار چه تعداد از این کالا داریم.")
async def get_product_inventory(product_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("inventory:read"))):
    return [InventoryRead(**inventory_to_dict(i)) for i in await InventoryService(db).get_product_inventory(product_id)]

@router.get("/low-stock", response_model=List[InventoryRead], 
            summary="⚠️ سیستم هشدار: کالاهای رو به اتمام!",
            description="لیست تمام کالاهایی که موجودی آن‌ها از «نقطه سفارش» کمتر شده است و نیاز به خرید و شارژ فوری دارند.")
async def get_low_stock_items(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("inventory:read"))):
    return [InventoryRead(**inventory_to_dict(i)) for i in await InventoryService(db).get_low_stock_items()]