# LogiTrack - سامانه هوشمند مدیریت لجستیک و انبار

## توضیحات پروژه
سامانه‌ای برای مدیریت یکپارچه انبار، موجودی، کاربران و فرآیند توزیع با هدف کاهش هزینه‌ها و افزایش سرعت عملیات لجستیکی.

## تکنولوژی‌های استفاده شده
- **Backend:** Python 3.11, FastAPI
- **Database:** PostgreSQL
- **Async Tasks:** Celery + Redis
- **Container:** Docker & Docker Compose
- **Auth:** JWT
- **Migrations:** Alembic

## ویژگی‌های کلیدی
- ✅ مدیریت هوشمند موجودی انبار (Reorder Point)
- ✅ تخصیص خودکار سفارش به رانندگان
- ✅ مدیریت دسترسی سطوح مختلف (RBAC)
- ✅ گزارش‌گیری آسنکرون (Excel/PDF)

## نحوه اجرا

### روش ۱: اجرا با Docker (پیشنهادی)
1. کلون کردن پروژه
2. تنظیم فایل `.env` بر اساس `.env.example`
3. اجرای دستور:
 uvicorn app.main:app --reload
