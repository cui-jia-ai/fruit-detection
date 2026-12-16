# -*- coding: utf-8 -*-
"""识别记录与预测结果的模型。"""
import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class PredictItem(BaseModel):
    label: str
    probability: float


class PredictResponse(BaseModel):
    record_id: Optional[int] = None
    predicted: str
    confidence: float
    topk: List[PredictItem] = Field(default_factory=list)
    model_key: str
    model_label: str
    elapsed_ms: float
    image_url: str = ""
    saved: bool = False


class RecordOut(BaseModel):
    id: int
    predicted: str
    confidence: float
    model_key: str
    model_label: str
    source: str
    image_url: str
    elapsed_ms: float
    created_at: Optional[datetime] = None
    username: Optional[str] = None

    class Config:
        from_attributes = True

    @classmethod
    def from_orm_record(cls, record, username: Optional[str] = None):
        return cls(
            id=record.id,
            predicted=record.predicted,
            confidence=record.confidence,
            model_key=record.model_key,
            model_label=record.model_label,
            source=record.source,
            image_url=record.image_url,
            elapsed_ms=record.elapsed_ms,
            created_at=record.created_at,
            username=username,
        )


class RecordDetail(RecordOut):
    topk: List[PredictItem] = Field(default_factory=list)
    filename: str = ""

    @classmethod
    def from_orm_record(cls, record, username: Optional[str] = None):
        try:
            topk = [PredictItem(**item) for item in json.loads(record.topk_json or "[]")]
        except (ValueError, TypeError):
            topk = []
        return cls(
            id=record.id,
            predicted=record.predicted,
            confidence=record.confidence,
            model_key=record.model_key,
            model_label=record.model_label,
            source=record.source,
            image_url=record.image_url,
            elapsed_ms=record.elapsed_ms,
            created_at=record.created_at,
            username=username,
            topk=topk,
            filename=record.filename,
        )


class RecordList(BaseModel):
    total: int
    page: int
    size: int
    items: List[RecordOut]
