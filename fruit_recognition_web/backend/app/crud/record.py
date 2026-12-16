# -*- coding: utf-8 -*-
"""识别记录的数据库操作。"""
import json
from datetime import date, datetime, timedelta
from typing import Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.record import RecognitionRecord
from app.models.user import User


def create(db: Session, user_id: int, predicted: str, confidence: float, topk: list,
           model_key: str, model_label: str, elapsed_ms: float, image_url: str,
           filename: str = "", source: str = "upload") -> RecognitionRecord:
    record = RecognitionRecord(
        user_id=user_id,
        filename=filename,
        image_url=image_url,
        predicted=predicted,
        confidence=confidence,
        topk_json=json.dumps(topk, ensure_ascii=False),
        model_key=model_key,
        model_label=model_label,
        elapsed_ms=elapsed_ms,
        source=source,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get(db: Session, record_id: int) -> Optional[RecognitionRecord]:
    return db.get(RecognitionRecord, record_id)


def list_records(db: Session, page: int, size: int, user_id: Optional[int] = None,
                 keyword: str = "", fruit: str = "", model_key: str = "") -> Tuple[int, list]:
    query = db.query(RecognitionRecord)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    if fruit:
        query = query.filter(RecognitionRecord.predicted == fruit)
    if model_key:
        query = query.filter(RecognitionRecord.model_key == model_key)
    if keyword:
        like = f"%{keyword.strip()}%"
        query = query.filter(
            or_(RecognitionRecord.predicted.like(like),
                RecognitionRecord.model_label.like(like),
                RecognitionRecord.filename.like(like))
        )
    total = query.count()
    items = (
        query.order_by(RecognitionRecord.id.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return total, items


def delete(db: Session, record: RecognitionRecord) -> None:
    db.delete(record)
    db.commit()


def count(db: Session, user_id: Optional[int] = None) -> int:
    query = db.query(RecognitionRecord)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    return query.count()


def count_today(db: Session, user_id: Optional[int] = None) -> int:
    start = datetime.combine(date.today(), datetime.min.time())
    query = db.query(RecognitionRecord).filter(RecognitionRecord.created_at >= start)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    return query.count()


def average_confidence(db: Session, user_id: Optional[int] = None) -> float:
    query = db.query(RecognitionRecord.confidence)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    values = [row[0] for row in query.all() if row[0] is not None]
    return round(sum(values) / len(values), 2) if values else 0.0


def group_by_fruit(db: Session, user_id: Optional[int] = None) -> list:
    query = db.query(RecognitionRecord.predicted, RecognitionRecord.id)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    counter = {}
    for predicted, _ in query.all():
        counter[predicted] = counter.get(predicted, 0) + 1
    return [{"name": k, "value": v} for k, v in sorted(counter.items(), key=lambda x: -x[1])]


def group_by_model(db: Session, user_id: Optional[int] = None) -> list:
    query = db.query(RecognitionRecord.model_label, RecognitionRecord.id)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    counter = {}
    for label, _ in query.all():
        key = label or "未知模型"
        counter[key] = counter.get(key, 0) + 1
    return [{"name": k, "value": v} for k, v in sorted(counter.items(), key=lambda x: -x[1])]


def trend(db: Session, days: int = 7, user_id: Optional[int] = None) -> list:
    """最近 N 天每天的识别数量。"""
    today = date.today()
    buckets = [(today - timedelta(days=offset)) for offset in range(days - 1, -1, -1)]
    start = datetime.combine(buckets[0], datetime.min.time())
    query = db.query(RecognitionRecord.created_at)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    rows = [row[0] for row in query.filter(RecognitionRecord.created_at >= start).all()]
    counter = {}
    for created_at in rows:
        if created_at:
            counter[created_at.date()] = counter.get(created_at.date(), 0) + 1
    return [
        {"date": day.strftime("%m-%d"), "value": counter.get(day, 0)}
        for day in buckets
    ]


def recent(db: Session, limit: int = 5, user_id: Optional[int] = None) -> list:
    query = db.query(RecognitionRecord)
    if user_id is not None:
        query = query.filter(RecognitionRecord.user_id == user_id)
    return query.order_by(RecognitionRecord.id.desc()).limit(limit).all()


def username_map(db: Session) -> dict:
    return {user.id: user.nickname or user.username for user in db.query(User).all()}
