import uvicorn

if __name__ == "__main__":
    # اجرای مستقیم سرور روی پورت ۸۰۰۰ با قابلیت بارگذاری خودکار تغییرات
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)                  