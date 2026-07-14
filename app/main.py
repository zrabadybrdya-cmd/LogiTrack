import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.api.v1.router import api_router
from app.core.exceptions import setup_exception_handlers
from app.database import engine, Base
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserRole


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print("✅ جدول‌های دیتابیس ساخته شدند.")

    async with AsyncSession(engine) as session:
        try:
            user_repo = UserRepository(session)
            all_users = await user_repo.get_all()
            has_admin = any(user.role == "admin" for user in all_users)

            if not has_admin:
                auth_service = AuthService(session)
                admin_data = UserCreate(
                    username="admin",
                    email="admin@logitrack.ir",
                    password="13899095",
                    role=UserRole.ADMIN,
                )
                await auth_service.register_user(admin_data)
                await session.commit()
                print("✅ ادمین پیش‌فرض ساخته شد | نام کاربری: admin | رمز عبور: 13899095")
            else:
                print("ℹ️ ادمین از قبل وجود دارد.")
        except Exception as e:
            print(f"❌ خطا در ساخت ادمین پیش‌فرض: {e}")
            await session.rollback()

    yield


# docs_url رو خودمون سفارشی می‌سازیم، ولی redoc_url رو فعال نگه می‌داریم
app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan,
    docs_url=None,
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

setup_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")


# ---------------- Swagger سفارشی با تم LogiTrack ----------------
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return HTMLResponse(
        """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8">
  <title>LogiTrack API | مستندات</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
  <link href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.0.0/Vazirmatn-font-face.css" rel="stylesheet" type="text/css" />
  <style>
    :root{
      --navy-900:#0c1e3a;
      --navy-800:#122a52;
      --navy-700:#1e3a8a;
      --navy-600:#16306e;
      --amber:#f5a524;
      --green:#22c55e;
      --red:#ef4444;
      --ink:#0f172a;
      --muted:#64748b;
      --line:#e2e8f0;
      --bg:#f8fafc;
    }
    *{ font-family:'Vazirmatn', sans-serif !important; }
    body{ margin:0; background:var(--bg); }

    /* هدر بالای صفحه */
    .top-bar{
      background:radial-gradient(circle at 20% 15%, var(--navy-800), var(--navy-900) 70%);
      color:#fff;
      padding:18px 32px;
      display:flex;
      align-items:center;
      justify-content:space-between;
      box-shadow:0 4px 14px rgba(0,0,0,.12);
    }
    .brand{
      display:flex;
      align-items:center;
      gap:10px;
      font-size:1.3rem;
      font-weight:800;
    }
    .brand .badge{
      font-size:.7rem;
      background:rgba(255,255,255,.12);
      padding:4px 10px;
      border-radius:999px;
      font-weight:600;
    }
    .top-actions{ display:flex; gap:10px; }
    .top-actions a{
      background:var(--amber);
      color:#0c1e3a;
      padding:8px 16px;
      border-radius:8px;
      font-weight:700;
      text-decoration:none;
      font-size:.9rem;
      transition:background .15s;
    }
    .top-actions a:hover{ background:#e59613; }
    .top-actions a.secondary{
      background:rgba(255,255,255,.12);
      color:#fff;
    }
    .top-actions a.secondary:hover{ background:rgba(255,255,255,.22); }

    /* بدنه Swagger */
    #swagger-ui{ max-width:1200px; margin:24px auto; padding:0 20px; }

    /* بلاک اطلاعات بالای Swagger */
    .swagger-ui .info{
      background:#fff;
      padding:28px;
      border-radius:14px;
      box-shadow:0 6px 20px rgba(15,23,42,.06);
      border-top:4px solid var(--navy-700);
    }
    .swagger-ui .info .title{
      color:var(--navy-900);
      font-weight:800;
      font-size:1.8rem;
    }
    .swagger-ui .info .title small{ background:var(--amber); color:#0c1e3a; padding:3px 10px; border-radius:8px; }
    .swagger-ui .info a{ color:var(--navy-700); }

    /* تگ‌ها (گروه‌های endpoint) */
    .swagger-ui .opblock-tag{
      background:#fff;
      color:var(--navy-900);
      border-radius:12px;
      border:1px solid var(--line);
      padding:14px 20px;
      margin:16px 0 8px 0;
      font-weight:800;
      box-shadow:0 2px 8px rgba(15,23,42,.04);
    }
    .swagger-ui .opblock-tag:hover{ background:#eef2ff; }

    /* باکس‌های endpoint */
    .swagger-ui .opblock{
      border-radius:12px !important;
      border:none !important;
      margin:10px 0 !important;
      box-shadow:0 3px 10px rgba(15,23,42,.05) !important;
      overflow:hidden;
    }
    .swagger-ui .opblock .opblock-summary{ padding:12px 16px; }
    .swagger-ui .opblock .opblock-summary-method{
      border-radius:8px;
      font-weight:800;
      min-width:80px;
    }

    /* رنگ متد‌ها */
    .swagger-ui .opblock.opblock-get{ background:rgba(30,58,138,.04); border-right:4px solid var(--navy-700) !important; }
    .swagger-ui .opblock.opblock-get .opblock-summary-method{ background:var(--navy-700); }

    .swagger-ui .opblock.opblock-post{ background:rgba(34,197,94,.05); border-right:4px solid var(--green) !important; }
    .swagger-ui .opblock.opblock-post .opblock-summary-method{ background:var(--green); }

    .swagger-ui .opblock.opblock-put{ background:rgba(245,165,36,.06); border-right:4px solid var(--amber) !important; }
    .swagger-ui .opblock.opblock-put .opblock-summary-method{ background:var(--amber); color:#0c1e3a; }

    .swagger-ui .opblock.opblock-delete{ background:rgba(239,68,68,.05); border-right:4px solid var(--red) !important; }
    .swagger-ui .opblock.opblock-delete .opblock-summary-method{ background:var(--red); }

    .swagger-ui .opblock.opblock-patch{ background:rgba(148,163,184,.08); border-right:4px solid #64748b !important; }
    .swagger-ui .opblock.opblock-patch .opblock-summary-method{ background:#64748b; }

    /* دکمه‌ها */
    .swagger-ui .btn{
      border-radius:8px !important;
      font-weight:700 !important;
      transition:transform .1s;
    }
    .swagger-ui .btn:active{ transform:scale(.98); }
    .swagger-ui .btn.authorize{
      background:var(--navy-700) !important;
      color:#fff !important;
      border:none !important;
    }
    .swagger-ui .btn.authorize:hover{ background:var(--navy-600) !important; }
    .swagger-ui .btn.authorize svg{ fill:#fff !important; }
    .swagger-ui .btn.execute{
      background:var(--amber) !important;
      color:#0c1e3a !important;
      border:none !important;
    }
    .swagger-ui .btn.execute:hover{ background:#e59613 !important; }
    .swagger-ui .btn.cancel{
      background:#fff !important;
      color:var(--red) !important;
      border:1.5px solid var(--red) !important;
    }

    /* اینپوت‌ها */
    .swagger-ui input[type=text],
    .swagger-ui input[type=email],
    .swagger-ui input[type=password],
    .swagger-ui textarea,
    .swagger-ui select{
      border-radius:8px !important;
      border:1.5px solid var(--line) !important;
      padding:10px !important;
      font-family:'Vazirmatn' !important;
    }
    .swagger-ui input:focus,
    .swagger-ui textarea:focus,
    .swagger-ui select:focus{
      border-color:var(--navy-700) !important;
      box-shadow:0 0 0 3px rgba(30,58,138,.12) !important;
      outline:none !important;
    }

    /* پاسخ‌ها (Response) */
    .swagger-ui .responses-inner{ background:#fff; border-radius:10px; padding:16px; }
    .swagger-ui .response-col_status{ font-weight:800; color:var(--navy-900); }

    /* نوار Filter بالای صفحه */
    .swagger-ui .filter .operation-filter-input{
      border-radius:10px !important;
      border:1.5px solid var(--line) !important;
      padding:10px !important;
    }

    /* اسکیما‌ها */
    .swagger-ui section.models{
      border-radius:12px !important;
      border:1px solid var(--line) !important;
      background:#fff;
    }
    .swagger-ui section.models h4{ color:var(--navy-900); font-weight:800; }

    /* پاورقی */
    .foot{
      text-align:center;
      color:var(--muted);
      font-size:.8rem;
      padding:20px;
    }

    /* راست‌چین کردن متن‌ها */
    .swagger-ui .opblock-summary-description,
    .swagger-ui .opblock-description-wrapper p,
    .swagger-ui .markdown p,
    .swagger-ui table tbody tr td,
    .swagger-ui .parameter__name,
    .swagger-ui .parameter__type,
    .swagger-ui .info .description{
      direction:rtl;
      text-align:right;
    }

    /* کد و JSON چپ‌چین بمونه (طبیعی‌تره) */
    .swagger-ui .highlight-code,
    .swagger-ui .microlight,
    .swagger-ui pre,
    .swagger-ui code{
      direction:ltr;
      text-align:left;
      font-family:'Consolas','Courier New',monospace !important;
    }
  </style>
</head>
<body>

  <!-- نوار بالا -->
  <div class="top-bar">
    <div class="brand">📦 LogiTrack API <span class="badge">نسخه 2.0</span></div>
    <div class="top-actions">
      <a href="/redoc" class="secondary">📄 مستندات مهندسی</a>
      <a href="/">🏠 بازگشت به سایت</a>
    </div>
  </div>

  <div id="swagger-ui"></div>

  <div class="foot">© سامانه هوشمند لجستیک LogiTrack — مستندات API</div>

  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = () => {
      window.ui = SwaggerUIBundle({
        url: '/openapi.json',
        dom_id: '#swagger-ui',
        deepLinking: true,
        filter: true,
        tryItOutEnabled: true,
        persistAuthorization: true,
        docExpansion: 'none',
        defaultModelsExpandDepth: -1,
      });
    };
  </script>

</body>
</html>
        """
    )


# ---------------- صفحه اصلی سایت ----------------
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
        <nav class="bg-blue-900 text-white p-4 shadow-lg">
            <div class="container mx-auto flex justify-between items-center">
                <h1 class="text-2xl font-bold flex items-center gap-2">
                    📦 LogiTrack <span class="text-sm bg-blue-700 px-2 py-1 rounded">نسخه 2.0</span>
                </h1>
                <a href="/login" class="bg-green-500 hover:bg-green-400 text-white px-5 py-2 rounded-lg font-bold transition duration-300 shadow-md">
                    ورود به پنل مدیریت 🔐
                </a>
            </div>
        </nav>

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


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
async def serve_login_page():
    return FileResponse("app/static/login.html")


@app.get("/register", response_class=HTMLResponse, include_in_schema=False)
async def serve_register_page():
    return FileResponse("app/static/register.html")


@app.get("/health", tags=["⚙️ ۰. وضعیت سیستم"], summary="🩺 تست سلامت سرور")
async def health_check():
    return {"status": "healthy", "app": settings.APP_NAME, "version": settings.APP_VERSION}