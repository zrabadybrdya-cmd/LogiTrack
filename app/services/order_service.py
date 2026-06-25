import uuid
from datetime import datetime
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.order_repository import OrderRepository
from app.repositories.product_repository import ProductRepository
from app.models.order import Order
from app.schemas.order import OrderCreate, OrderStatus
from app.services.inventory_service import InventoryService
from app.services.driver_service import DriverService
from app.core.exceptions import (
    NotFoundError,
    NoDriverAvailableError,
    LogiTrackException,
)


class OrderService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.order_repo = OrderRepository(session)
        self.product_repo = ProductRepository(session)
        self.inventory_service = InventoryService(session)
        self.driver_service = DriverService(session)

    def _generate_order_number(self) -> str:
        return f"ORD-{uuid.uuid4().hex[:8].upper()}"

    async def create_order(self, data: OrderCreate) -> Order:
        product = await self.product_repo.get_by_id(data.product_id)
        if not product:
            raise NotFoundError("محصول", data.product_id)

        total_weight = product.weight * data.quantity

        # Step 1: Reserve inventory (with row lock)
        await self.inventory_service.reserve_inventory(
            data.product_id, data.warehouse_id, data.quantity
        )

        # Step 2: Find suitable driver
        driver = await self.driver_service.get_suitable_driver(total_weight)
        if not driver:
            # Release reservation if no driver available
            await self.inventory_service.release_reservation(
                data.product_id, data.warehouse_id, data.quantity
            )
            # Actually restore reservation
            inventory = await self.inventory_service.inventory_repo.get_by_product_and_warehouse(
                data.product_id, data.warehouse_id
            )
            if inventory:
                inventory.reserved_quantity = max(0, inventory.reserved_quantity - data.quantity)
                inventory.quantity += data.quantity
                await self.session.flush()
            raise NoDriverAvailableError()

        # Step 3: Create order
        order = Order(
            order_number=self._generate_order_number(),
            product_id=data.product_id,
            warehouse_id=data.warehouse_id,
            driver_id=driver.id,
            quantity=data.quantity,
            total_weight=total_weight,
            destination_address=data.destination_address,
            status=OrderStatus.ASSIGNED.value,
        )
        order = await self.order_repo.create(order)

        # Step 4: Confirm inventory decrease and update driver load
        await self.inventory_service.release_reservation(
            data.product_id, data.warehouse_id, data.quantity
        )
        driver.current_load += total_weight
        await self.session.flush()

        return order

    async def update_order_status(self, order_id: int, status: OrderStatus) -> Order:
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            raise NotFoundError("سفارش", order_id)

        if order.status == OrderStatus.CANCELLED.value:
            raise LogiTrackException("سفارش لغو شده قابل تغییر نیست")

        if order.status == OrderStatus.DELIVERED.value:
            raise LogiTrackException("سفارش تحویل داده شده قابل تغییر نیست")

        order.status = status.value

        if status == OrderStatus.DELIVERED:
            order.delivered_at = datetime.utcnow()
            # Release driver load
            if order.driver_id:
                from app.repositories.driver_repository import DriverRepository
                driver_repo = DriverRepository(self.session)
                driver = await driver_repo.get_by_id(order.driver_id)
                if driver:
                    driver.current_load = max(0, driver.current_load - order.total_weight)

        if status == OrderStatus.CANCELLED:
            # Restore inventory
            inventory = await self.inventory_service.inventory_repo.get_by_product_and_warehouse(
                order.product_id, order.warehouse_id
            )
            if inventory:
                inventory.quantity += order.quantity
                if order.driver_id:
                    from app.repositories.driver_repository import DriverRepository
                    driver_repo = DriverRepository(self.session)
                    driver = await driver_repo.get_by_id(order.driver_id)
                    if driver:
                        driver.current_load = max(0, driver.current_load - order.total_weight)

        await self.session.flush()
        await self.session.refresh(order)
        return order

    async def get_order(self, order_id: int) -> Order:
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            raise NotFoundError("سفارش", order_id)
        return order

    async def get_all_orders(self) -> List[Order]:
        return await self.order_repo.get_all_with_relations()

    async def get_pending_orders(self) -> List[Order]:
        return await self.order_repo.get_pending_orders()

    async def assign_driver_manually(self, order_id: int, driver_id: int) -> Order:
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            raise NotFoundError("سفارش", order_id)

        driver = await self.driver_service.get_driver(driver_id)
        if driver.remaining_capacity < order.total_weight:
            raise LogiTrackException(
                f"ظرفیت راننده کافی نیست. ظرفیت آزاد: {driver.remaining_capacity:.2f}kg"
            )

        old_driver_id = order.driver_id
        if old_driver_id:
            from app.repositories.driver_repository import DriverRepository
            driver_repo = DriverRepository(self.session)
            old_driver = await driver_repo.get_by_id(old_driver_id)
            if old_driver:
                old_driver.current_load = max(0, old_driver.current_load - order.total_weight)

        order.driver_id = driver_id
        order.status = OrderStatus.ASSIGNED.value
        driver.current_load += order.total_weight
        await self.session.flush()
        await self.session.refresh(order)
        return order
    
        