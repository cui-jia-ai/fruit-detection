# -*- coding: utf-8 -*-
"""数据表模型统一出口，导入本包即可拿到所有表。"""
from app.models.record import RecognitionRecord
from app.models.user import User

__all__ = ["User", "RecognitionRecord"]
