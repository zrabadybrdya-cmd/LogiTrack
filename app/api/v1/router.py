from fastapi import APIRouter
from app.api.v1 import auth, warehouses, products, inventory, orders, drivers, reports

api_router = APIRouter()

# اینجا به سیستم میگیم روی هر پوشه چه تیتری بزنه!
api_router.include_router(auth.router, prefix="/auth", tags=["🔐 ۱. احراز هویت و کاربران"])
api_router.include_router(warehouses.router, prefix="/warehouses", tags=["🏢 ۲. مدیریت انبارها"])
api_router.include_router(products.router, prefix="/products", tags=["📦 ۳. مدیریت محصولات"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["📊 ۴. کنترل موجودی"])
api_router.include_router(orders.router, prefix="/orders", tags=["🚚 ۵. سفارشات و تخصیص بار"])
api_router.include_router(drivers.router, prefix="/drivers", tags=["👨‍✈️ ۶. مدیریت رانندگان"])
api_router.include_router(reports.router, prefix="/reports", tags=["📈 ۷. گزارش‌گیری و آمار"])