# -*- coding: utf-8 -*-
"""数据库连接：SQLAlchemy 引擎、会话、ORM 基类与依赖注入用的 get_db。"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

# SQLite 需要关闭线程检查（FastAPI 的同步路由在线程池里执行）
connect_args = {"check_same_thread": False} if settings.db_engine != "mysql" else {}

engine = create_engine(
    settings.sqlalchemy_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """每个请求一个数据库会话，请求结束自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
