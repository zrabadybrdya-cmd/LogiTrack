from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "logitrack",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.inventory_tasks",
        "app.tasks.report_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Tehran",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "check-inventory-levels": {
            "task": "app.tasks.inventory_tasks.check_all_inventory_levels",
            "schedule": crontab(minute="*/30"),
        },
    },
)