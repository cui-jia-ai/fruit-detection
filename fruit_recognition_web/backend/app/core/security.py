# -*- coding: utf-8 -*-
"""密码哈希与登录令牌。

为了不引入 bcrypt / pyjwt 等需要编译的依赖，这里用标准库实现：
- 密码：PBKDF2-HMAC-SHA256 + 随机盐
- 令牌：payload 的 HMAC-SHA256 签名（结构同 JWT，但不依赖第三方库）
"""
import base64
import hashlib
import hmac
import json
import os
import time
from typing import Optional

from app.core.config import settings

_ITERATIONS = 120_000


def hash_password(password: str) -> str:
    """返回 pbkdf2_sha256$迭代次数$盐$摘要。"""
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt, expected = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, AttributeError):
        return False


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(user_id: int, role: str) -> str:
    payload = {
        "sub": user_id,
        "role": role,
        "exp": int(time.time()) + settings.token_expire_hours * 3600,
    }
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(settings.secret_key.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{body}.{signature}"


def decode_access_token(token: str) -> Optional[dict]:
    """校验签名与有效期，返回 payload；非法或过期返回 None。"""
    try:
        body, signature = token.split(".")
        expected = hmac.new(
            settings.secret_key.encode("utf-8"), body.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(_b64decode(body))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except (ValueError, KeyError, json.JSONDecodeError):
        return None
