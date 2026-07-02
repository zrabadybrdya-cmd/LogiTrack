# LogiTrack - سامانه هوشمند مدیریت لجستیک و انبار

## توضیحات
سامانه مدیریت یکپارچه انبار، موجودی، کاربران و فرآیند توزیع با هدف کاهش هزینه‌ها و افزایش سرعت عملیات.

## تکنولوژی‌ها
- Python 3.11 + FastAPI
- PostgreSQL
- Redis + Celery
- Docker

## اجرا

### با Docker:
```bash
docker-compose up --build

## با uvicorn:
'''bash
uvicorn app.main:App --reload
