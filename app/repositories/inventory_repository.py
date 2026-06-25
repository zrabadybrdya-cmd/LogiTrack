from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from app.models.inventory import Inventory
from app.models.product import Product
from app.repositories.base import BaseRepository


class InventoryRepository(BaseRepository[Inventory]):
    def __init__(self, session: AsyncSession):
        super().__init__(Inventory, session)

    async def get_by_product_and_warehouse(
        self, product_id: int, warehouse_id: int
    ) -> Optional[Inventory]:
        result = await self.session.execute(
            select(Inventory)
            .where(
                Inventory.product_id == product_id,
                Inventory.warehouse_id == warehouse_id,
            )
            .with_for_update()  # Lock row for concurrent access
        )
        return result.scalar_one_or_none()

    async def get_by_product_and_warehouse_no_lock(
        self, product_id: int, warehouse_id: int
    ) -> Optional[Inventory]:
        result = await self.session.execute(
            select(Inventory).where(
                Inventory.product_id == product_id,
                Inventory.warehouse_id == warehouse_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_warehouse_inventory(self, warehouse_id: int) -> List[Inventory]:
        result = await self.session.execute(
            select(Inventory)
            .options(selectinload(Inventory.product))
            .where(Inventory.warehouse_id == warehouse_id)
        )
        return list(result.scalars().all())

    async def get_product_inventory_all_warehouses(
        self, product_id: int
    ) -> List[Inventory]:
        result = await self.session.execute(
            select(Inventory)
            .options(selectinload(Inventory.warehouse))
            .where(Inventory.product_id == product_id)
        )
        return list(result.scalars().all())

    async def get_low_stock_items(self) -> List[Inventory]:
        """Return inventory items where quantity <= reorder_point"""
        result = await self.session.execute(
            select(Inventory)
            .join(Product, Inventory.product_id == Product.id)
            .options(selectinload(Inventory.product), selectinload(Inventory.warehouse))
            .where(Inventory.quantity <= Product.reorder_point)
            .where(Product.is_active == True)
        )
        return list(result.scalars().all())

    async def update_quantity(
        self, inventory_id: int, new_quantity: int
    ) -> Optional[Inventory]:
        await self.session.execute(
            update(Inventory)
            .where(Inventory.id == inventory_id)
            .values(quantity=new_quantity)
        )
        return await self.get_by_id(inventory_id)