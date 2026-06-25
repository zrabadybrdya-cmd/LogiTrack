from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.driver import Driver
from app.repositories.base import BaseRepository


class DriverRepository(BaseRepository[Driver]):
    def __init__(self, session: AsyncSession):
        super().__init__(Driver, session)

    async def get_available_drivers(self) -> List[Driver]:
        result = await self.session.execute(
            select(Driver)
            .options(selectinload(Driver.user))
            .where(Driver.is_available == True)
            .order_by(Driver.current_load.asc())
        )
        return list(result.scalars().all())

    async def get_by_user_id(self, user_id: int) -> Optional[Driver]:
        result = await self.session.execute(
            select(Driver).where(Driver.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_drivers_with_capacity(self, required_weight: float) -> List[Driver]:
        """Get available drivers that can carry the required weight"""
        result = await self.session.execute(
            select(Driver)
            .options(selectinload(Driver.user))
            .where(Driver.is_available == True)
            .where(
                (Driver.vehicle_capacity - Driver.current_load) >= required_weight
            )
            .order_by((Driver.vehicle_capacity - Driver.current_load).desc())
        )
        return list(result.scalars().all())
    