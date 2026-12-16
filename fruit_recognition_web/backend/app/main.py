# -*- coding: utf-8 -*-
"""FastAPI 应用入口：建表、初始化账号、挂载静态资源与路由。

启动：D:\\Python\\python.exe -m uvicorn app.main:app --reload --port 8008
文档：http://127.0.0.1:8008/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes import admin, auth, models, predict, records, stats
from app.core.config import BASE_DIR, settings
from app.core.database import Base, SessionLocal, engine
from app.crud import user as user_crud
from app.schemas.user import UserCreate
from app.services.inference import inference_service

app = FastAPI(
    title=settings.app_name,
    description="基于 PyTorch + FastAPI 的水果图像识别系统：用户端可上传/拍照识别、查看历史；管理端可管理用户、记录与模型。",
    version=settings.version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 上传的图片通过 /media/uploads/xxx.jpg 直接访问
app.mount(settings.media_url, StaticFiles(directory=str(settings.media_dir)), name="media")

for router in (auth.router, predict.router, records.router, models.router, stats.router, admin.router):
    app.include_router(router)


def _init_database() -> None:
    """建表（MySQL 需先手动建库）并写入默认账号。"""
    if settings.db_engine == "mysql":
        # 库不存在时给出明确提示，而不是抛一堆 SQLAlchemy 堆栈
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if user_crud.count(db) == 0:
            user_crud.create(db, UserCreate(
                username=settings.admin_username,
                password=settings.admin_password,
                nickname="系统管理员",
            ), role="admin")
            user_crud.create(db, UserCreate(
                username=settings.demo_username,
                password=settings.demo_password,
                nickname="体验用户",
            ), role="user")
            print(f"[init] 已创建默认账号：{settings.admin_username}/{settings.admin_password}"
                  f"（管理员）、{settings.demo_username}/{settings.demo_password}（普通用户）")
    finally:
        db.close()


@app.on_event("startup")
def on_startup() -> None:
    _init_database()
    # 后台预热默认模型，避免第一次识别等太久
    inference_service.warmup(settings.default_model)


# 前端构建产物（frontend/dist）：存在时直接由后端托管，一条命令即可跑起整站
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/", include_in_schema=False)
def index():
    if FRONTEND_DIST.exists():
        return FileResponse(FRONTEND_DIST / "index.html")
    return {
        "name": settings.app_name,
        "version": settings.version,
        "docs": "/docs",
        "hint": "前端未构建：在 frontend 目录执行 npm run build，或 npm run dev 后访问 5173",
    }


@app.get("/api/health", tags=["根"])
def health():
    return {"status": "ok", "database": settings.db_engine}
