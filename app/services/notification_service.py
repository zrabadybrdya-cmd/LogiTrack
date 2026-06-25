import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for sending notifications - can be extended to email/SMS"""

    @staticmethod
    def send_low_stock_alert(data: Dict[str, Any]) -> None:
        logger.warning(
            f"[LOW STOCK ALERT] Product: {data['product_name']} (ID: {data['product_id']}) "
            f"in Warehouse ID: {data['warehouse_id']} - "
            f"Current: {data['current_quantity']}, Reorder Point: {data['reorder_point']}"
        )

    @staticmethod
    def send_order_notification(order_id: int, status: str, driver_id: int) -> None:
        logger.info(
            f"[ORDER UPDATE] Order ID: {order_id}, Status: {status}, Driver: {driver_id}"
        )