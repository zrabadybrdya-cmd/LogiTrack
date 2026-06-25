from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class LogiTrackException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(LogiTrackException):
    def __init__(self, resource: str, resource_id):
        super().__init__(f"{resource} با شناسه {resource_id} یافت نشد", 404)


class InsufficientInventoryError(LogiTrackException):
    def __init__(self, available: int, requested: int):
        super().__init__(
            f"موجودی کافی نیست. موجودی فعلی: {available}، مقدار درخواستی: {requested}",
            status.HTTP_409_CONFLICT,
        )


class PermissionDeniedError(LogiTrackException):
    def __init__(self):
        super().__init__("دسترسی غیرمجاز", 403)


class DuplicateError(LogiTrackException):
    def __init__(self, resource: str):
        super().__init__(f"{resource} قبلاً وجود دارد", 409)


class NoDriverAvailableError(LogiTrackException):
    def __init__(self):
        super().__init__("راننده‌ای با ظرفیت کافی یافت نشد", 422)


def setup_exception_handlers(app: FastAPI):
    @app.exception_handler(LogiTrackException)
    async def logitrack_exception_handler(request: Request, exc: LogiTrackException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_type": type(exc).__name__},
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"detail": "خطای داخلی سرور", "error_type": "InternalServerError"},
        )