import pytest
from unittest.mock import patch, AsyncMock
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.order_service import OrderService
from app.schemas.order import OrderCreate, OrderStatus
from app.core.exceptions import NoDriverAvailableError, NotFoundError


class TestOrderService:

    @pytest.mark.asyncio
    async def test_create_order_success(
        self,
        test_db: AsyncSession,
        sample_product,
        sample_warehouse,
        sample_inventory,
        sample_driver,
    ):
        """تست ایجاد موفق سفارش با تخصیص خودکار راننده"""
        service = OrderService(test_db)

        with patch(
            "app.tasks.inventory_tasks.send_low_stock_notification.delay"
        ):
            order = await service.create_order(
                OrderCreate(
                    product_id=sample_product.id,
                    warehouse_id=sample_warehouse.id,
                    quantity=5,
                    destination_address="تهران، خیابان آزادی، پلاک ۱۲",
                )
            )

        assert order is not None
        assert order.product_id == sample_product.id
        assert order.quantity == 5
        assert order.driver_id == sample_driver.id
        assert order.status in ["assigned", "pending"]
        assert order.total_weight == sample_product.weight * 5

    @pytest.mark.asyncio
    async def test_create_order_no_driver_raises(
        self,
        test_db: AsyncSession,
        sample_product,
        sample_warehouse,
        sample_inventory,
    ):
        """تست خطا در صورت نبود راننده"""
        service = OrderService(test_db)

        with pytest.raises(NoDriverAvailableError):
            await service.create_order(
                OrderCreate(
                    product_id=sample_product.id,
                    warehouse_id=sample_warehouse.id,
                    quantity=5,
                    destination_address="تهران، خیابان انقلاب، پلاک ۵",
                )
            )

    @pytest.mark.asyncio
    async def test_create_order_invalid_product_raises(
        self,
        test_db: AsyncSession,
        sample_warehouse,
    ):
        """تست خطا برای محصول نامعتبر"""
        service = OrderService(test_db)

        with pytest.raises(NotFoundError):
            await service.create_order(
                OrderCreate(
                    product_id=9999,
                    warehouse_id=sample_warehouse.id,
                    quantity=5,
                    destination_address="تهران، خیابان ولیعصر",
                )
            )

    @pytest.mark.asyncio
    async def test_update_order_status_delivered(
        self,
        test_db: AsyncSession,
        sample_product,
        sample_warehouse,
        sample_inventory,
        sample_driver,
    ):
        """تست تغییر وضعیت سفارش به تحویل‌داده‌شده"""
        service = OrderService(test_db)

        with patch(
            "app.tasks.inventory_tasks.send_low_stock_notification.delay"
        ):
            order = await service.create_order(
                OrderCreate(
                    product_id=sample_product.id,
                    warehouse_id=sample_warehouse.id,
                    quantity=2,
                    destination_address="تهران، میدان آزادی",
                )
            )

        updated = await service.update_order_status(order.id, OrderStatus.DELIVERED)
        assert updated.status == "delivered"
        assert updated.delivered_at is not None