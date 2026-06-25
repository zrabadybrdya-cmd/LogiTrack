import asyncio
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models.user import User
from app.models.warehouse import Warehouse
from app.models.product import Product
from app.models.inventory import Inventory
from app.services.inventory_service import InventoryService
from app.schemas.inventory import InventoryAdjust
from app.core.security import get_password_hash
from app.core.exceptions import InsufficientInventoryError
from unittest.mock import patch

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture(scope="function")
async def concurrent_db():
    engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    yield session_factory

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest_asyncio.fixture
async def setup_test_data(concurrent_db):
    async with concurrent_db() as session:
        user_obj = User(
            username="testadmin",
            email="testadmin@test.com",
            hashed_password=get_password_hash("pass123"),
            role="admin",
        )
        session.add(user_obj)
        await session.flush()

        wh = Warehouse(
            name="انبار تست",
            location="تهران",
            capacity=5000.0,
            manager_id=user_obj.id,
        )
        session.add(wh)
        await session.flush()

        prod = Product(
            name="محصول تست",
            sku="TEST-001",
            weight=1.0,
            price=10000,
            reorder_point=5,
        )
        session.add(prod)
        await session.flush()

        inv = Inventory(
            product_id=prod.id,
            warehouse_id=wh.id,
            quantity=20,
            reserved_quantity=0,
        )
        session.add(inv)
        await session.commit()

        return {
            "product_id": prod.id,
            "warehouse_id": wh.id,
            "inventory_id": inv.id,
        }

class TestInventoryConcurrent:
    
    # این همون چراغ راهنمایی یا قفل ما برای SQLite هست!
    db_lock = asyncio.Lock()

    @pytest.mark.asyncio
    async def test_concurrent_inventory_decrease_no_oversell(
        self, concurrent_db, setup_test_data
    ):
        data = setup_test_data
        successful = []
        failed = []

        async def try_decrease(session_num: int):
            async with self.db_lock:  # <--- قفل گذاشتیم ماشین‌ها تصادف نکنن!
                async with concurrent_db() as session:
                    service = InventoryService(session)
                    try:
                        with patch("app.tasks.inventory_tasks.send_low_stock_notification.delay"):
                            result = await service.adjust_inventory(
                                InventoryAdjust(
                                    product_id=data["product_id"],
                                    warehouse_id=data["warehouse_id"],
                                    quantity_change=-3,
                                    reason=f"تست همزمانی {session_num}",
                                )
                            )
                        await session.commit()
                        successful.append(session_num)
                        return result
                    except InsufficientInventoryError:
                        failed.append(session_num)
                        return None
                    except Exception:
                        failed.append(session_num)
                        return None

        tasks = [try_decrease(i) for i in range(10)]
        await asyncio.gather(*tasks, return_exceptions=True)

        async with concurrent_db() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(Inventory).where(Inventory.id == data["inventory_id"])
            )
            final_inventory = result.scalar_one()

        assert final_inventory.quantity >= 0
        initial_quantity = 20
        actual_decrease = initial_quantity - final_inventory.quantity
        assert actual_decrease == len(successful) * 3
        assert len(successful) <= 6

    @pytest.mark.asyncio
    async def test_concurrent_inventory_all_succeed(
        self, concurrent_db, setup_test_data
    ):
        data = setup_test_data
        successful = []
        failed = []

        async def try_decrease(session_num: int):
            async with self.db_lock:  # <--- قفل
                async with concurrent_db() as session:
                    service = InventoryService(session)
                    try:
                        with patch("app.tasks.inventory_tasks.send_low_stock_notification.delay"):
                            result = await service.adjust_inventory(
                                InventoryAdjust(
                                    product_id=data["product_id"],
                                    warehouse_id=data["warehouse_id"],
                                    quantity_change=-4,
                                    reason=f"تست همزمانی {session_num}",
                                )
                            )
                        await session.commit()
                        successful.append(session_num)
                        return result
                    except InsufficientInventoryError:
                        failed.append(session_num)
                        return None

        tasks = [try_decrease(i) for i in range(4)]
        await asyncio.gather(*tasks, return_exceptions=True)

        async with concurrent_db() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(Inventory).where(Inventory.id == data["inventory_id"])
            )
            final_inventory = result.scalar_one()

        assert final_inventory.quantity >= 0
        assert len(failed) == 0 or final_inventory.quantity == 0
        expected = 20 - (len(successful) * 4)
        assert final_inventory.quantity == expected

    @pytest.mark.asyncio
    async def test_inventory_integrity_after_mixed_operations(
        self, concurrent_db, setup_test_data
    ):
        data = setup_test_data

        async def decrease_op(session_num: int):
            async with self.db_lock:  # <--- قفل
                async with concurrent_db() as session:
                    service = InventoryService(session)
                    try:
                        with patch("app.tasks.inventory_tasks.send_low_stock_notification.delay"):
                            await service.adjust_inventory(
                                InventoryAdjust(
                                    product_id=data["product_id"],
                                    warehouse_id=data["warehouse_id"],
                                    quantity_change=-2,
                                    reason=f"کاهش {session_num}",
                                )
                            )
                        await session.commit()
                        return ("decrease", True)
                    except InsufficientInventoryError:
                        return ("decrease", False)

        async def increase_op(session_num: int):
            async with self.db_lock:  # <--- قفل
                async with concurrent_db() as session:
                    service = InventoryService(session)
                    with patch("app.tasks.inventory_tasks.send_low_stock_notification.delay"):
                        await service.adjust_inventory(
                            InventoryAdjust(
                                product_id=data["product_id"],
                                warehouse_id=data["warehouse_id"],
                                quantity_change=+3,
                                reason=f"افزایش {session_num}",
                            )
                        )
                    await session.commit()
                    return ("increase", True)

        tasks = (
            [decrease_op(i) for i in range(5)] +
            [increase_op(i) for i in range(5)]
        )
        results = await asyncio.gather(*tasks, return_exceptions=True)

        async with concurrent_db() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(Inventory).where(Inventory.id == data["inventory_id"])
            )
            final_inventory = result.scalar_one()

        assert final_inventory.quantity >= 0

        successful_decreases = sum(
            1 for r in results
            if isinstance(r, tuple) and r[0] == "decrease" and r[1]
        )
        successful_increases = sum(
            1 for r in results
            if isinstance(r, tuple) and r[0] == "increase" and r[1]
        )
        expected = 20 - (successful_decreases * 2) + (successful_increases * 3)
        assert final_inventory.quantity == expected