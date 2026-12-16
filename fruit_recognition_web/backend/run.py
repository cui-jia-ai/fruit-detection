# -*- coding: utf-8 -*-
"""一键启动后端：python run.py

等价于：python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8008
"""
import uvicorn

from app.core.config import settings

if __name__ == "__main__":
    print(f"启动 {settings.app_name}")
    print(f"接口文档：http://{settings.host}:{settings.port}/docs")
    print(f"数据库引擎：{settings.db_engine}")
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)
