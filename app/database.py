from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

class Base(DeclarativeBase):
    pass

# آدرس رو مستقیم دادیم بهش که دیگه نره از جای دیگه بخونه!
# (تنظیمات استخر کانکشن رو هم برداشتیم چون SQLite بهشون نیازی نداره)
engine = create_async_engine(
    "sqlite+aiosqlite:///./logitrack.db",
    echo=settings.DEBUG,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()