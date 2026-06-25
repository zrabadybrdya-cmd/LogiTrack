from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal

class ProductBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    sku: str = Field(..., min_length=3, max_length=50)
    description: Optional[str] = None
    weight: float = Field(..., gt=0)
    price: Decimal = Field(..., gt=0)
    reorder_point: int = Field(default=10, ge=0)

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    weight: Optional[float] = Field(None, gt=0)
    price: Optional[Decimal] = Field(None, gt=0)
    reorder_point: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None

class ProductRead(ProductBase):
    id: int
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}