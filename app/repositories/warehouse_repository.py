from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.warehouse import Warehouse
from app.repositories.base import BaseRepository


class WarehouseRepository(BaseRepository[Warehouse]):
    def __init__(self, session: AsyncSession):
        super().__init__(Warehouse, session)

    async def get_active_warehouses(self) -> List[Warehouse]:
        result = await self.session.execute(
            select(Warehouse).where(Warehouse.is_active == True)
        )
        return list(result.scalars().all())

    async def get_by_manager(self, manager_id: int) -> List[Warehouse]:
        result = await self.session.execute(
            select(Warehouse).where(Warehouse.manager_id == manager_id)
        )
        return list(result.scalars().all())
    
