from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.repositories.product_repository import ProductRepository
from app.models.product import Product
from app.models.user import User
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate
from app.api.dependencies import require_permission
from app.core.exceptions import NotFoundError, DuplicateError

router = APIRouter()


@router.post("/", response_model=ProductRead, status_code=201)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("product:create")),
):
    repo = ProductRepository(db)
    existing = await repo.get_by_sku(data.sku)
    if existing:
        raise DuplicateError(f"محصول با SKU {data.sku}")

    product = Product(
        name=data.name,
        sku=data.sku,
        description=data.description,
        weight=data.weight,
        price=data.price,
        reorder_point=data.reorder_point,
    )
    return await repo.create(product)


@router.get("/", response_model=List[ProductRead])
async def list_products(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("product:read")),
):
    repo = ProductRepository(db)
    return await repo.get_active_products()


@router.get("/{product_id}", response_model=ProductRead)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("product:read")),
):
    repo = ProductRepository(db)
    product = await repo.get_by_id(product_id)
    if not product:
        raise NotFoundError("محصول", product_id)
    return product


@router.patch("/{product_id}", response_model=ProductRead)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("product:update")),
):
    repo = ProductRepository(db)
    product = await repo.get_by_id(product_id)
    if not product:
        raise NotFoundError("محصول", product_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)

    await db.flush()
    await db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("product:delete")),
):
    repo = ProductRepository(db)
    product = await repo.get_by_id(product_id)
    if not product:
        raise NotFoundError("محصول", product_id)
    product.is_active = False
    await db.flush()