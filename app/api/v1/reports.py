import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.report_service import ReportService
from app.models.user import User
from app.api.dependencies import require_permission
from app.tasks.report_tasks import generate_excel_report, generate_pdf_report
from app.config import settings

router = APIRouter()

@router.post(
    "/generate/excel", 
    summary="📊 درخواست تولید گزارش اکسل (Excel)",
    description="سیستم بدون اینکه کند شود، در پس‌زمینه یک فایل اکسل کامل از میزان فروش، وضعیت انبارها و موجودی‌های بحرانی تولید می‌کند. (خروجی این دکمه یک Task ID برای پیگیری است)."
)
async def generate_excel(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("report:generate"))):
    task = generate_excel_report.delay(await ReportService(db).get_report_data())
    return {"message": "گزارش Excel در حال تولید است", "task_id": task.id, "status": "processing"}

@router.post(
    "/generate/pdf", 
    summary="📄 درخواست تولید گزارش پی‌دی‌اف (PDF)",
    description="تولید یک فایل PDF رسمی و زیبا برای ارائه به مدیران ارشد شامل خلاصه‌ی کل فعالیت‌های لجستیک."
)
async def generate_pdf(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("report:generate"))):
    task = generate_pdf_report.delay(await ReportService(db).get_report_data())
    return {"message": "گزارش PDF در حال تولید است", "task_id": task.id, "status": "processing"}

@router.get(
    "/status/{task_id}", 
    summary="⏳ پیگیری وضعیت آماده شدن گزارش",
    description="شناسه (Task ID) دریافتی از مراحل قبل را اینجا وارد کنید تا متوجه شوید فایلتان آماده دانلود است یا خیر."
)
async def get_task_status(task_id: str, current_user: User = Depends(require_permission("report:read"))):
    from celery.result import AsyncResult
    from app.celery_app import celery_app
    result = AsyncResult(task_id, app=celery_app)
    response = {"task_id": task_id, "status": result.status}
    if result.ready(): response["result" if result.successful() else "error"] = result.result
    return response

@router.get(
    "/download/{filename}", 
    summary="📥 دانلود فایل گزارش",
    description="نام فایل تولید شده را وارد کنید تا مستقیماً روی سیستم شما دانلود شود."
)
async def download_report(filename: str, current_user: User = Depends(require_permission("report:read"))):
    if "/" in filename or "\\" in filename or ".." in filename: raise HTTPException(status_code=400, detail="نام فایل نامعتبر است")
    filepath = os.path.join(settings.REPORTS_DIR, filename)
    if not os.path.exists(filepath): raise HTTPException(status_code=404, detail="فایل یافت نشد")
    return FileResponse(path=filepath, filename=filename)

@router.get(
    "/summary", 
    summary="📱 مشاهده داشبورد آماری (بدون دانلود)",
    description="دریافت لحظه‌ایِ کل آمارهای سیستم (تعداد سفارشات، درآمد کل، اقلام بحرانی) به صورت متن برای نمایش در داشبورد وب‌سایت."
)
async def get_report_summary(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_permission("report:read"))):
    return await ReportService(db).get_report_data()