from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class InventoryRead(BaseModel):
    id: int
    product_id: int
    warehouse_id: int
    quantity: int
    reserved_quantity: int
    available_quantity: int
    last_updated: datetime
    model_config = {"from_attributes": True}

    @classmethod
    def model_validate(cls, obj, **kwargs):
        if hasattr(obj, 'available_quantity'):
            data = {
                'id': obj.id,
                'product_id': obj.product_id,
                'warehouse_id': obj.warehouse_id,
                'quantity': obj.quantity,
                'reserved_quantity': obj.reserved_quantity,
                'available_quantity': obj.available_quantity,
                'last_updated': obj.last_updated,
            }
            return cls(**data)
        return super().model_validate(obj, **kwargs)

class InventoryUpdate(BaseModel):
    quantity: int = Field(..., ge=0)

class InventoryAdjust(BaseModel):
    product_id: int
    warehouse_id: int
    quantity_change: int
    reason: str = Field(..., min_length=3)

class InventorySetup(BaseModel):
    product_id: int
    warehouse_id: int
    initial_quantity: int = Field(default=0, ge=0)