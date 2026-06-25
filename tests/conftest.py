import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient, ASGITransport

from app.database import Base, get_db
from app.main import app
from app.models import user, warehouse, product, inventory, order, driver  # noqa
from app.core.security import get_password_hash, create_access_token
from app.models.user import User
from app.models.warehouse import Warehouse
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.driver import Driver


TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_db() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    test_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async with test_session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_user(test_db: AsyncSession) -> User:
    user_obj = User(
        username="admin",
        email="admin@test.com",
        hashed_password=get_password_hash("adminpass123"),
        role="admin",
        is_active=True,
    )
    test_db.add(user_obj)
    await test_db.flush()
    await test_db.refresh(user_obj)
    return user_obj


@pytest_asyncio.fixture
async def admin_token(admin_user: User) -> str:
    return create_access_token(
        {"sub": str(admin_user.id), "username": admin_user.username, "role": admin_user.role}
    )


@pytest_asyncio.fixture
async def warehouse_manager_user(test_db: AsyncSession) -> User:
    user_obj = User(
        username="manager1",
        email="manager@test.com",
        hashed_password=get_password_hash("managerpass123"),
        role="warehouse_manager",
        is_active=True,
    )
    test_db.add(user_obj)
    await test_db.flush()
    await test_db.refresh(user_obj)
    return user_obj


@pytest_asyncio.fixture
async def driver_user(test_db: AsyncSession) -> User:
    user_obj = User(
        username="driver1",
        email="driver@test.com",
        hashed_password=get_password_hash("driverpass123"),
        role="driver",
        is_active=True,
    )
    test_db.add(user_obj)
    await test_db.flush()
    await test_db.refresh(user_obj)
    return user_obj


@pytest_asyncio.fixture
async def sample_warehouse(test_db: AsyncSession, admin_user: User) -> Warehouse:
    wh = Warehouse(
        name="انبار مرکزی",
        location="تهران، منطقه صنعتی",
        capacity=10000.0,
        manager_id=admin_user.id,
    )
    test_db.add(wh)
    await test_db.flush()
    await test_db.refresh(wh)
    return wh


@pytest_asyncio.fixture
async def sample_product(test_db: AsyncSession) -> Product:
    prod = Product(
        name="لپ‌تاپ تست",
        sku="LAP-001",
        description="لپ‌تاپ برای تست",
        weight=2.5,
        price=25000000,
        reorder_point=5,
    )
    test_db.add(prod)
    await test_db.flush()
    await test_db.refresh(prod)
    return prod


@pytest_asyncio.fixture
async def sample_inventory(
    test_db: AsyncSession, sample_product: Product, sample_warehouse: Warehouse
) -> Inventory:
    inv = Inventory(
        product_id=sample_product.id,
        warehouse_id=sample_warehouse.id,
        quantity=50,
        reserved_quantity=0,
    )
    test_db.add(inv)
    await test_db.flush()
    await test_db.refresh(inv)
    return inv


@pytest_asyncio.fixture
async def sample_driver(test_db: AsyncSession, driver_user: User) -> Driver:
    drv = Driver(
        user_id=driver_user.id,
        vehicle_capacity=1000.0,
        current_load=0.0,
        is_available=True,
        current_location="تهران",
    )
    test_db.add(drv)
    await test_db.flush()
    await test_db.refresh(drv)
    return drv
