# -*- coding: utf-8 -*-
"""识别记录表：保存每次预测的图片、结果与所用模型。"""
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class RecognitionRecord(Base):
    __tablename__ = "recognition_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)

    filename = Column(String(200), default="")
    image_url = Column(String(300), default="")
    predicted = Column(String(50), nullable=False)
    confidence = Column(Float, default=0.0)
    topk_json = Column(Text, default="[]")
    model_key = Column(String(50), default="")
    model_label = Column(String(80), default="")
    elapsed_ms = Column(Float, default=0.0)
    source = Column(String(20), default="upload")  # upload / camera
    created_at = Column(DateTime, default=datetime.now, index=True)

    owner = relationship("User", back_populates="records")
