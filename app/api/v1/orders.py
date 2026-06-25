from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.order_service import OrderService
from app.models.user import User
from app.schemas.order import OrderCreate, OrderRead, OrderUpdate, OrderStatus
from app.api.dependencies import require_permission

router = APIRouter()


@router.post("/", response_model=OrderRead, status_code=201)
async def create_order(
    data: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order:create")),
):
    """ایجاد سفارش جدید با تخصیص خودکار راننده"""
    service = OrderService(db)
    return await service.create_order(data)


@router.get("/", response_model=List[OrderRead])
async def list_orders(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order:read")),
):
    service = OrderService(db)
    return await service.get_all_orders()


@router.get("/pending", response_model=List[OrderRead])
async def list_pending_orders(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order:read")),
):
    service = OrderService(db)
    return await service.get_pending_orders()


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order:read")),
):
    service = OrderService(db)
    return await service.get_order(order_id)


@router.patch("/{order_id}/status", response_model=OrderRead)
async def update_order_status(
    order_id: int,
    data: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order:update")),
):
    service = OrderService(db)
    return await service.update_order_status(order_id, data.status)


@router.post("/{order_id}/assign-driver/{driver_id}", response_model=OrderRead)
async def assign_driver(
    order_id: int,
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order:assign")),
):
    """تخصیص دستی راننده به سفارش"""
    service = OrderService(db)
    return await service.assign_driver_manually(order_id, driver_id)