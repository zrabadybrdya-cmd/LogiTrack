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


@router.post("/", response_model=WarehouseRead, status_code=201)
async def create_warehouse(
    data: WarehouseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("warehouse:create")),
):
    repo = WarehouseRepository(db)
    warehouse = Warehouse(
        name=data.name,
        location=data.location,
        capacity=data.capacity,
        manager_id=data.manager_id,
    )
    return await repo.create(warehouse)


@router.get("/", response_model=List[WarehouseRead])
async def list_warehouses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("warehouse:read")),
):
    repo = WarehouseRepository(db)
    return await repo.get_active_warehouses()


@router.get("/{warehouse_id}", response_model=WarehouseRead)
async def get_warehouse(
    warehouse_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("warehouse:read")),
):
    repo = WarehouseRepository(db)
    warehouse = await repo.get_by_id(warehouse_id)
    if not warehouse:
        raise NotFoundError("انبار", warehouse_id)
    return warehouse


@router.patch("/{warehouse_id}", response_model=WarehouseRead)
async def update_warehouse(
    warehouse_id: int,
    data: WarehouseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("warehouse:update")),
):
    repo = WarehouseRepository(db)
    warehouse = await repo.get_by_id(warehouse_id)
    if not warehouse:
        raise NotFoundError("انبار", warehouse_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(warehouse, field, value)

    await db.flush()
    await db.refresh(warehouse)
    return warehouse


@router.delete("/{warehouse_id}", status_code=204)
async def delete_warehouse(
    warehouse_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("warehouse:delete")),
):
    repo = WarehouseRepository(db)
    deleted = await repo.delete(warehouse_id)
    if not deleted:
        raise NotFoundError("انبار", warehouse_id)