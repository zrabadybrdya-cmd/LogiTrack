from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.inventory_service import InventoryService
from app.models.user import User
from app.schemas.inventory import (
    InventoryRead, InventoryAdjust, InventorySetup
)
from app.api.dependencies import require_permission

router = APIRouter()


def inventory_to_dict(inv) -> dict:
    return {
        "id": inv.id,
        "product_id": inv.product_id,
        "warehouse_id": inv.warehouse_id,
        "quantity": inv.quantity,
        "reserved_quantity": inv.reserved_quantity,
        "available_quantity": inv.available_quantity,
        "last_updated": inv.last_updated,
    }


@router.post("/setup", response_model=InventoryRead, status_code=201)
async def setup_inventory(
    data: InventorySetup,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:update")),
):
    """راه‌اندازی موجودی اولیه محصول در انبار"""
    service = InventoryService(db)
    inv = await service.setup_inventory(data)
    return InventoryRead(**inventory_to_dict(inv))


@router.post("/adjust", response_model=InventoryRead)
async def adjust_inventory(
    data: InventoryAdjust,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:adjust")),
):
    """تنظیم موجودی (افزایش یا کاهش)"""
    service = InventoryService(db)
    inv = await service.adjust_inventory(data)
    return InventoryRead(**inventory_to_dict(inv))


@router.get("/warehouse/{warehouse_id}", response_model=List[InventoryRead])
async def get_warehouse_inventory(
    warehouse_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
):
    """موجودی تمام کالاهای یک انبار"""
    service = InventoryService(db)
    items = await service.get_warehouse_inventory(warehouse_id)
    return [InventoryRead(**inventory_to_dict(i)) for i in items]


@router.get("/product/{product_id}", response_model=List[InventoryRead])
async def get_product_inventory(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
):
    """موجودی یک محصول در تمام انبارها"""
    service = InventoryService(db)
    items = await service.get_product_inventory(product_id)
    return [InventoryRead(**inventory_to_dict(i)) for i in items]


@router.get("/low-stock", response_model=List[InventoryRead])
async def get_low_stock_items(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
):
    """اقلام با موجودی بحرانی"""
    service = InventoryService(db)
    items = await service.get_low_stock_items()
    return [InventoryRead(**inventory_to_dict(i)) for i in items]
