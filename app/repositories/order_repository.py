from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.order import Order
from app.repositories.base import BaseRepository


class OrderRepository(BaseRepository[Order]):
    def __init__(self, session: AsyncSession):
        super().__init__(Order, session)

    async def get_by_order_number(self, order_number: str) -> Optional[Order]:
        result = await self.session.execute(
            select(Order).where(Order.order_number == order_number)
        )
        return result.scalar_one_or_none()

    async def get_driver_orders(self, driver_id: int) -> List[Order]:
        result = await self.session.execute(
            select(Order)
            .options(selectinload(Order.product))
            .where(Order.driver_id == driver_id)
        )
        return list(result.scalars().all())

    async def get_pending_orders(self) -> List[Order]:
        result = await self.session.execute(
            select(Order)
            .options(selectinload(Order.product), selectinload(Order.warehouse))
            .where(Order.status == "pending")
        )
        return list(result.scalars().all())

    async def get_orders_by_status(self, status: str) -> List[Order]:
        result = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.product),
                selectinload(Order.driver),
            )
            .where(Order.status == status)
        )
        return list(result.scalars().all())

    async def get_all_with_relations(self) -> List[Order]:
        result = await self.session.execute(
            select(Order).options(
                selectinload(Order.product),
                selectinload(Order.warehouse),
                selectinload(Order.driver),
            )
        )
        return list(result.scalars().all())