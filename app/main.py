import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from app.config import settings
from app.api.v1.router import api_router
from app.core.exceptions import setup_exception_handlers
from app.database import engine, Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

setup_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")

# این همون سایت گرافیکی و خوشگلیه که کارفرما قراره ببینه!
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def serve_beautiful_website():
    html_content = """
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>LogiTrack | سامانه هوشمند لجستیک</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.0.0/Vazirmatn-font-face.css" rel="stylesheet" type="text/css" />
        <style> body { font-family: 'Vazirmatn', sans-serif; background-color: #f3f4f6; } </style>
    </head>
    <body class="text-blue-800">
        <!-- نوار بالا -->
        <nav class="bg-blue-900 text-white p-4 shadow-lg">
            <div class="container mx-auto flex justify-between items-center">
                <h1 class="text-2xl font-bold flex items-center gap-2">
                    📦 LogiTrack <span class="text-sm bg-blue-700 px-2 py-1 rounded">نسخه 2.0</span>
                </h1>
                <a href="/docs" class="bg-green-500 hover:bg-green-400 text-white px-5 py-2 rounded-lg font-bold transition duration-300 shadow-md">
                    ورود به پنل مدیریت 🔐
                </a>
            </div>
        </nav>

        <!-- بخش هیرو (معرفی) -->
        <div class="container mx-auto mt-10 p-4">
            <div class="bg-white rounded-2xl shadow-xl overflow-hidden flex flex-col md:flex-row">
                <div class="p-10 md:w-1/2 flex flex-col justify-center">
                    <h2 class="text-4xl font-extrabold text-blue-900 mb-4">سامانه مدیریت انبار!</h2>
                    <p class="text-lg text-black-600 mb-8 leading-relaxed">
                        سامانه هوشمند LogiTrack با استفاده از الگوریتم‌های پیشرفته، مرسولات شما را به صورت خودکار به رانندگان تخصیص داده و از اتمام موجودی انبارهای شما جلوگیری می‌کند.
                    </p>
                    <div class="flex gap-4">
                        <a href="/docs" class="bg-red-600 hover:bg-blue-500 text-white px-6 py-3 rounded-lg font-bold shadow-lg transition">تست سیستم (API) 🚀</a>
                        <a href="/redoc" class="bg-black-200 hover:bg-gray-300 text-gray-800 px-6 py-3 rounded-lg font-bold shadow transition">مستندات مهندسی 📄</a>
                    </div>
                </div>
                <div class="md:w-1/2 bg-blue-100 flex items-center justify-center p-10">
                    <div class="grid grid-cols-2 gap-4 w-full">
                        <div class="bg-white p-6 rounded-xl shadow-md text-center border-b-4 border-blue-500">
                            <div class="text-4xl mb-2">🤖</div>
                            <h3 class="font-bold text-yellow-800">تخصیص هوشمند</h3>
                        </div>
                        <div class="bg-white p-6 rounded-xl shadow-md text-center border-b-4 border-red-500">
                            <div class="text-4xl mb-2">🚨</div>
                            <h3 class="font-bold text-yellow-800">هشدار موجودی</h3>
                        </div>
                        <div class="bg-white p-6 rounded-xl shadow-md text-center border-b-4 border-green-500">
                            <div class="text-4xl mb-2">📊</div>
                            <h3 class="font-bold text-yellow-800">گزارش‌گیری سریع</h3>
                        </div>
                        <div class="bg-white p-6 rounded-xl shadow-md text-center border-b-4 border-purple-500">
                            <div class="text-4xl mb-2">🛡️</div>
                            <h3 class="font-bold text-yellow-800">امنیت لایه‌ای</h3>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/health", tags=["⚙️ ۰. وضعیت سیستم"], summary="🩺 تست سلامت سرور")
async def health_check():
    return {"status": "healthy", "app": settings.APP_NAME, "version": settings.APP_VERSION}