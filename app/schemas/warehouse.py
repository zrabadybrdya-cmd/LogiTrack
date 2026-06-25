from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class WarehouseBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    location: str = Field(..., min_length=5, max_length=255)
    capacity: float = Field(..., gt=0)

class WarehouseCreate(WarehouseBase):
    manager_id: Optional[int] = None

class WarehouseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    location: Optional[str] = None
    capacity: Optional[float] = Field(None, gt=0)
    manager_id: Optional[int] = None
    is_active: Optional[bool] = None

class WarehouseRead(WarehouseBase):
    id: int
    manager_id: Optional[int]
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}