# -*- coding: utf-8 -*-
"""统计相关的数据库查询（组合 user / record 两个模块的结果）。"""
from sqlalchemy.orm import Session

from app.crud import record as record_crud
from app.crud import user as user_crud


def user_overview(db: Session, user_id: int) -> dict:
    distribution = record_crud.group_by_fruit(db, user_id)
    return {
        "total_records": record_crud.count(db, user_id),
        "today_records": record_crud.count_today(db, user_id),
        "avg_confidence": record_crud.average_confidence(db, user_id),
        "favorite_fruit": distribution[0]["name"] if distribution else "暂无",
        "distribution": distribution,
        "models": record_crud.group_by_model(db, user_id),
        "trend": record_crud.trend(db, 7, user_id),
        "recent": record_crud.recent(db, 5, user_id),
    }


def admin_overview(db: Session) -> dict:
    distribution = record_crud.group_by_fruit(db)
    return {
        "total_users": user_crud.count(db),
        "total_records": record_crud.count(db),
        "today_records": record_crud.count_today(db),
        "avg_confidence": record_crud.average_confidence(db),
        "favorite_fruit": distribution[0]["name"] if distribution else "暂无",
        "distribution": distribution,
        "models": record_crud.group_by_model(db),
        "trend": record_crud.trend(db, 7),
    }
