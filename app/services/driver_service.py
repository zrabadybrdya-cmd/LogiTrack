from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.driver_repository import DriverRepository
from app.repositories.user_repository import UserRepository
from app.models.driver import Driver
from app.schemas.driver import DriverCreate, DriverUpdate
from app.core.exceptions import NotFoundError, DuplicateError


class DriverService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.driver_repo = DriverRepository(session)
        self.user_repo = UserRepository(session)

    async def create_driver(self, data: DriverCreate) -> Driver:
        user = await self.user_repo.get_by_id(data.user_id)
        if not user:
            raise NotFoundError("کاربر", data.user_id)

        existing = await self.driver_repo.get_by_user_id(data.user_id)
        if existing:
            raise DuplicateError("پروفایل راننده برای این کاربر")

        driver = Driver(
            user_id=data.user_id,
            vehicle_capacity=data.vehicle_capacity,
            current_location=data.current_location,
        )
        return await self.driver_repo.create(driver)

    async def update_driver(self, driver_id: int, data: DriverUpdate) -> Driver:
        driver = await self.driver_repo.get_by_id(driver_id)
        if not driver:
            raise NotFoundError("راننده", driver_id)

        if data.vehicle_capacity is not None:
            driver.vehicle_capacity = data.vehicle_capacity
        if data.is_available is not None:
            driver.is_available = data.is_available
        if data.current_location is not None:
            driver.current_location = data.current_location

        await self.session.flush()
        await self.session.refresh(driver)
        return driver

    async def get_available_drivers(self) -> List[Driver]:
        return await self.driver_repo.get_available_drivers()

    async def get_suitable_driver(self, required_weight: float) -> Optional[Driver]:
        """Find best driver based on weight capacity and load"""
        drivers = await self.driver_repo.get_drivers_with_capacity(required_weight)
        if not drivers:
            return None
        # Return driver with best capacity utilization (closest to full but still fits)
        return min(
            drivers,
            key=lambda d: d.vehicle_capacity - d.current_load - required_weight,
        )

    async def get_driver(self, driver_id: int) -> Driver:
        driver = await self.driver_repo.get_by_id(driver_id)
        if not driver:
            raise NotFoundError("راننده", driver_id)
        return driver

    async def get_all_drivers(self) -> List[Driver]:
        return await self.driver_repo.get_all()