# -*- coding: utf-8 -*-
"""当前用户的统计数据（个人中心 / 首页概览）。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.crud import stats as stats_crud
from app.models.user import User
from app.schemas.record import RecordOut

router = APIRouter(prefix="/api/stats", tags=["统计"])


@router.get("/overview", summary="我的识别概览")
def overview(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = stats_crud.user_overview(db, current.id)
    data["recent"] = [RecordOut.from_orm_record(item) for item in data["recent"]]
    return data
