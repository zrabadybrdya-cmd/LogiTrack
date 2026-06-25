from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.driver_service import DriverService
from app.models.user import User
from app.schemas.driver import DriverCreate, DriverRead, DriverUpdate
from app.api.dependencies import require_permission

router = APIRouter()


def driver_to_dict(d) -> dict:
    return {
        "id": d.id,
        "user_id": d.user_id,
        "vehicle_capacity": d.vehicle_capacity,
        "current_load": d.current_load,
        "is_available": d.is_available,
        "current_location": d.current_location,
        "remaining_capacity": d.remaining_capacity,
        "created_at": d.created_at,
    }


@router.post("/", response_model=DriverRead, status_code=201)
async def create_driver(
    data: DriverCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("driver:create")),
):
    service = DriverService(db)
    driver = await service.create_driver(data)
    return DriverRead(**driver_to_dict(driver))


@router.get("/", response_model=List[DriverRead])
async def list_drivers(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("driver:read")),
):
    service = DriverService(db)
    drivers = await service.get_all_drivers()
    return [DriverRead(**driver_to_dict(d)) for d in drivers]


@router.get("/available", response_model=List[DriverRead])
async def list_available_drivers(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("driver:read")),
):
    service = DriverService(db)
    drivers = await service.get_available_drivers()
    return [DriverRead(**driver_to_dict(d)) for d in drivers]


@router.get("/{driver_id}", response_model=DriverRead)
async def get_driver(
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("driver:read")),
):
    service = DriverService(db)
    driver = await service.get_driver(driver_id)
    return DriverRead(**driver_to_dict(driver))


@router.patch("/{driver_id}", response_model=DriverRead)
async def update_driver(
    driver_id: int,
    data: DriverUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("driver:update")),
):
    service = DriverService(db)
    driver = await service.update_driver(driver_id, data)
    return DriverRead(**driver_to_dict(driver))