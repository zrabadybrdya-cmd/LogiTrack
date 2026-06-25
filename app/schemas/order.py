from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class OrderStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class OrderBase(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int = Field(..., gt=0)
    destination_address: str = Field(..., min_length=10)

class OrderCreate(OrderBase):
    pass

class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    driver_id: Optional[int] = None

class OrderRead(OrderBase):
    id: int
    order_number: str
    driver_id: Optional[int]
    total_weight: float
    status: OrderStatus
    created_at: datetime
    updated_at: Optional[datetime]
    delivered_at: Optional[datetime]
    model_config = {"from_attributes": True}