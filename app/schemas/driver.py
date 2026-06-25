from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class DriverBase(BaseModel):
    vehicle_capacity: float = Field(..., gt=0)
    current_location: Optional[str] = None

class DriverCreate(DriverBase):
    user_id: int

class DriverUpdate(BaseModel):
    vehicle_capacity: Optional[float] = Field(None, gt=0)
    is_available: Optional[bool] = None
    current_location: Optional[str] = None

class DriverRead(DriverBase):
    id: int
    user_id: int
    current_load: float
    is_available: bool
    remaining_capacity: float
    created_at: datetime
    model_config = {"from_attributes": True}

    @classmethod
    def model_validate(cls, obj, **kwargs):
        if hasattr(obj, 'remaining_capacity'):
            data = {
                'id': obj.id,
                'user_id': obj.user_id,
                'vehicle_capacity': obj.vehicle_capacity,
                'current_load': obj.current_load,
                'is_available': obj.is_available,
                'current_location': obj.current_location,
                'remaining_capacity': obj.remaining_capacity,
                'created_at': obj.created_at,
            }
            return cls(**data)
        return super().model_validate(obj, **kwargs)