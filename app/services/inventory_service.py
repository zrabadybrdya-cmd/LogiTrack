from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.warehouse_repository import WarehouseRepository
from app.models.inventory import Inventory
from app.schemas.inventory import InventoryAdjust, InventorySetup
from app.core.exceptions import (
    NotFoundError,
    InsufficientInventoryError,
    DuplicateError,
)
from app.tasks.inventory_tasks import send_low_stock_notification


class InventoryService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.inventory_repo = InventoryRepository(session)
        self.product_repo = ProductRepository(session)
        self.warehouse_repo = WarehouseRepository(session)

    async def setup_inventory(self, data: InventorySetup) -> Inventory:
        product = await self.product_repo.get_by_id(data.product_id)
        if not product:
            raise NotFoundError("محصول", data.product_id)

        warehouse = await self.warehouse_repo.get_by_id(data.warehouse_id)
        if not warehouse:
            raise NotFoundError("انبار", data.warehouse_id)

        existing = await self.inventory_repo.get_by_product_and_warehouse_no_lock(
            data.product_id, data.warehouse_id
        )
        if existing:
            raise DuplicateError("موجودی این محصول در این انبار")

        inventory = Inventory(
            product_id=data.product_id,
            warehouse_id=data.warehouse_id,
            quantity=data.initial_quantity,
        )
        return await self.inventory_repo.create(inventory)

    async def adjust_inventory(self, data: InventoryAdjust) -> Inventory:
        """
        Thread-safe inventory adjustment using SELECT FOR UPDATE
        Handles concurrent access properly
        """
        inventory = await self.inventory_repo.get_by_product_and_warehouse(
            data.product_id, data.warehouse_id
        )
        if not inventory:
            raise NotFoundError(
                f"موجودی محصول {data.product_id} در انبار {data.warehouse_id}", ""
            )

        new_quantity = inventory.quantity + data.quantity_change
        if new_quantity < 0:
            raise InsufficientInventoryError(
                inventory.available_quantity, abs(data.quantity_change)
            )

        inventory.quantity = new_quantity
        await self.session.flush()
        await self.session.refresh(inventory)

        # Check reorder point and send notification asynchronously
        product = await self.product_repo.get_by_id(data.product_id)
        if product and inventory.quantity <= product.reorder_point:
            send_low_stock_notification.delay(
                product_id=data.product_id,
                product_name=product.name,
                warehouse_id=data.warehouse_id,
                current_quantity=inventory.quantity,
                reorder_point=product.reorder_point,
            )

        return inventory

    async def decrease_inventory(
        self, product_id: int, warehouse_id: int, quantity: int
    ) -> Inventory:
        """Decrease inventory with lock - used during order creation"""
        inventory = await self.inventory_repo.get_by_product_and_warehouse(
            product_id, warehouse_id
        )
        if not inventory:
            raise NotFoundError(f"موجودی محصول {product_id} در انبار {warehouse_id}", "")

        if inventory.available_quantity < quantity:
            raise InsufficientInventoryError(inventory.available_quantity, quantity)

        inventory.quantity -= quantity
        await self.session.flush()
        await self.session.refresh(inventory)

        product = await self.product_repo.get_by_id(product_id)
        if product and inventory.quantity <= product.reorder_point:
            send_low_stock_notification.delay(
                product_id=product_id,
                product_name=product.name,
                warehouse_id=warehouse_id,
                current_quantity=inventory.quantity,
                reorder_point=product.reorder_point,
            )

        return inventory

    async def reserve_inventory(
        self, product_id: int, warehouse_id: int, quantity: int
    ) -> Inventory:
        """Reserve items for an order"""
        inventory = await self.inventory_repo.get_by_product_and_warehouse(
            product_id, warehouse_id
        )
        if not inventory:
            raise NotFoundError(f"موجودی محصول {product_id}", "")

        if inventory.available_quantity < quantity:
            raise InsufficientInventoryError(inventory.available_quantity, quantity)

        inventory.reserved_quantity += quantity
        await self.session.flush()
        return inventory

    async def release_reservation(
        self, product_id: int, warehouse_id: int, quantity: int
    ) -> Inventory:
        """Release reserved items"""
        inventory = await self.inventory_repo.get_by_product_and_warehouse(
            product_id, warehouse_id
        )
        if not inventory:
            raise NotFoundError(f"موجودی محصول {product_id}", "")

        inventory.reserved_quantity = max(0, inventory.reserved_quantity - quantity)
        inventory.quantity -= quantity
        await self.session.flush()
        return inventory

    async def get_warehouse_inventory(self, warehouse_id: int) -> List[Inventory]:
        warehouse = await self.warehouse_repo.get_by_id(warehouse_id)
        if not warehouse:
            raise NotFoundError("انبار", warehouse_id)
        return await self.inventory_repo.get_warehouse_inventory(warehouse_id)

    async def get_product_inventory(self, product_id: int) -> List[Inventory]:
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise NotFoundError("محصول", product_id)
        return await self.inventory_repo.get_product_inventory_all_warehouses(product_id)

    async def get_low_stock_items(self) -> List[Inventory]:
        return await self.inventory_repo.get_low_stock_items()