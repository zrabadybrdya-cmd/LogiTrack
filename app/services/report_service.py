import os
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.order_repository import OrderRepository
from app.repositories.inventory_repository import InventoryRepository
from app.config import settings


class ReportService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.order_repo = OrderRepository(session)
        self.inventory_repo = InventoryRepository(session)

    async def get_report_data(self) -> Dict[str, Any]:
        orders = await self.order_repo.get_all_with_relations()
        low_stock = await self.inventory_repo.get_low_stock_items()

        total_revenue = sum(
            float(o.product.price) * o.quantity
            for o in orders
            if o.status == "delivered" and o.product
        )

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "total_orders": len(orders),
            "delivered_orders": len([o for o in orders if o.status == "delivered"]),
            "pending_orders": len([o for o in orders if o.status == "pending"]),
            "total_revenue": total_revenue,
            "low_stock_count": len(low_stock),
            "orders": [
                {
                    "order_number": o.order_number,
                    "product": o.product.name if o.product else "N/A",
                    "quantity": o.quantity,
                    "status": o.status,
                    "destination": o.destination_address,
                    "weight": o.total_weight,
                    "created_at": o.created_at.isoformat() if o.created_at else "",
                }
                for o in orders
            ],
            "low_stock_items": [
                {
                    "product": item.product.name if item.product else "N/A",
                    "warehouse": item.warehouse.name if item.warehouse else "N/A",
                    "quantity": item.quantity,
                    "reorder_point": item.product.reorder_point if item.product else 0,
                }
                for item in low_stock
            ],
        }  