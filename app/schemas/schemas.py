from pydantic import BaseModel, Field, model_validator
from typing import Optional

class RegisterSchema(BaseModel):
    name: str = Field(..., description="نام و نام خانوادگی کاربر")
    username_or_email: str = Field(..., description="نام کاربری یا ایمیل کاربر")
    password: str = Field(..., description="رمز عبور حساب کاربری")
    role: str = Field(..., description="نقش کاربر: admin, driver, store_manager")
    
    store_name: Optional[str] = None
    store_address: Optional[str] = None

    @model_validator(mode='after')
    def check_store_fields(self):
        if self.role == "store_manager":
            if not self.store_name or not self.store_name.strip() or not self.store_address or not self.store_address.strip():
                raise ValueError("برای نقش مسئول فروشگاه، وارد کردن نام و آدرس فروشگاه الزامی است.")
        return self

class LoginSchema(BaseModel):
    username_or_email: str
    password: str