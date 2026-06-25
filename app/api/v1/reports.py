import os
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.report_service import ReportService
from app.models.user import User
from app.api.dependencies import require_permission
from app.tasks.report_tasks import generate_excel_report, generate_pdf_report
from app.config import settings

router = APIRouter()


@router.post("/generate/excel")
async def generate_excel(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("report:generate")),
):
    """تولید گزارش Excel در پس‌زمینه"""
    service = ReportService(db)
    report_data = await service.get_report_data()
    task = generate_excel_report.delay(report_data)
    return {
        "message": "گزارش Excel در حال تولید است",
        "task_id": task.id,
        "status": "processing",
    }


@router.post("/generate/pdf")
async def generate_pdf(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("report:generate")),
):
    """تولید گزارش PDF در پس‌زمینه"""
    service = ReportService(db)
    report_data = await service.get_report_data()
    task = generate_pdf_report.delay(report_data)
    return {
        "message": "گزارش PDF در حال تولید است",
        "task_id": task.id,
        "status": "processing",
    }


@router.get("/status/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: User = Depends(require_permission("report:read")),
):
    """وضعیت task تولید گزارش"""
    from celery.result import AsyncResult
    from app.celery_app import celery_app

    result = AsyncResult(task_id, app=celery_app)
    response = {"task_id": task_id, "status": result.status}

    if result.ready():
        if result.successful():
            response["result"] = result.result
        else:
            response["error"] = str(result.result)

    return response


@router.get("/download/{filename}")
async def download_report(
    filename: str,
    current_user: User = Depends(require_permission("report:read")),
):
    """دانلود فایل گزارش"""
    # Security check - prevent path traversal
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="نام فایل نامعتبر است")

    filepath = os.path.join(settings.REPORTS_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="فایل یافت نشد")

    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    if filename.endswith(".pdf"):
        media_type = "application/pdf"

    return FileResponse(
        path=filepath,
        filename=filename,
        media_type=media_type,
    )


@router.get("/summary")
async def get_report_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("report:read")),
):
    """خلاصه گزارش بدون دانلود فایل"""
    service = ReportService(db)
    return await service.get_report_data()