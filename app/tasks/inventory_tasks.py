import logging
from app.celery_app import celery_app
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.inventory_tasks.send_low_stock_notification",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def send_low_stock_notification(
    self,
    product_id: int,
    product_name: str,
    warehouse_id: int,
    current_quantity: int,
    reorder_point: int,
):
    """Send low stock notification asynchronously"""
    try:
        NotificationService.send_low_stock_alert(
            {
                "product_id": product_id,
                "product_name": product_name,
                "warehouse_id": warehouse_id,
                "current_quantity": current_quantity,
                "reorder_point": reorder_point,
            }
        )
        logger.info(f"Low stock notification sent for product {product_id}")
        return {"status": "sent", "product_id": product_id}
    except Exception as exc:
        logger.error(f"Failed to send notification: {exc}")
        raise self.retry(exc=exc)


@celery_app.task(
    name="app.tasks.inventory_tasks.check_all_inventory_levels",
    bind=True,
)
def check_all_inventory_levels(self):
    """Periodic task to check all inventory levels"""
    from sqlalchemy import create_engine, text
    from app.config import settings

    logger.info("Checking all inventory levels...")

    try:
        engine = create_engine(
            settings.DATABASE_URL.replace("+asyncpg", "+psycopg2")
            if "+asyncpg" in settings.DATABASE_URL
            else settings.DATABASE_URL
        )

        with engine.connect() as conn:
            result = conn.execute(
                text("""
                    SELECT i.id, i.product_id, p.name, p.reorder_point, 
                           i.quantity, i.warehouse_id
                    FROM inventories i
                    JOIN products p ON i.product_id = p.id
                    WHERE i.quantity <= p.reorder_point AND p.is_active = true
                """)
            )
            low_stock_items = result.fetchall()

        for item in low_stock_items:
            send_low_stock_notification.delay(
                product_id=item.product_id,
                product_name=item.name,
                warehouse_id=item.warehouse_id,
                current_quantity=item.quantity,
                reorder_point=item.reorder_point,
            )

        logger.info(f"Found {len(low_stock_items)} low stock items")
        return {"checked": True, "low_stock_count": len(low_stock_items)}

    except Exception as exc:
        logger.error(f"Error checking inventory levels: {exc}")
        raise self.retry(exc=exc, countdown=300)