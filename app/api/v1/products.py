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

@router.post("/", response_model=ProductRead, status_code=201, 
             summary="➕ تعریف محصول (کالا) جدید",
             description="ثبت کالای جدید با مشخصات مهمی مثل کد کالا (SKU)، وزن محصول (برای محاسبه بار راننده) و نقطه سفارش (حداقل موجودی مجاز).")
async def create_product(data: ProductCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("product:create"))):
    repo = ProductRepository(db)
    if await repo.get_by_sku(data.sku): raise DuplicateError(f"محصول با کد {data.sku}")
    product = Product(**data.model_dump())
    return await repo.create(product)

@router.get("/", response_model=List[ProductRead], 
            summary="📜 مشاهده کاتالوگ محصولات",
            description="لیست تمام محصولاتی که در شرکت تعریف شده‌اند را برمی‌گرداند.")
async def list_products(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("product:read"))):
    return await ProductRepository(db).get_active_products()

@router.get("/{product_id}", response_model=ProductRead, 
            summary="🔎 بررسی مشخصات یک کالا",
            description="دیدن اطلاعات دقیق یک محصول شامل قیمت، وزن و نقطه بحرانی موجودی.")
async def get_product(product_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("product:read"))):
    product = await ProductRepository(db).get_by_id(product_id)
    if not product: raise NotFoundError("محصول", product_id)
    return product

@router.patch("/{product_id}", response_model=ProductRead, 
              summary="📝 آپدیت قیمت یا مشخصات کالا",
              description="تغییر قیمت، وزن یا توضیحات کالا توسط مدیر.")
async def update_product(product_id: int, data: ProductUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("product:update"))):
    repo = ProductRepository(db)
    product = await repo.get_by_id(product_id)
    if not product: raise NotFoundError("محصول", product_id)
    for field, value in data.model_dump(exclude_unset=True).items(): setattr(product, field, value)
    await db.flush()
    await db.refresh(product)
    return product

@router.delete("/{product_id}", status_code=204, 
               summary="🗑️ حذف کالا از کاتالوگ",
               description="کالا غیرفعال می‌شود تا دیگر در سفارشات جدید قابل انتخاب نباشد.")
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("product:delete"))):
    product = await ProductRepository(db).get_by_id(product_id)
    if not product: raise NotFoundError("محصول", product_id)
    product.is_active = False
    await db.flush()