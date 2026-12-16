# -*- coding: utf-8 -*-
"""全局配置：从 backend/.env 读取，未配置时给出可直接运行的默认值。

数据库支持两种引擎（改 .env 里的 DB_ENGINE 即可切换）：
- sqlite：零配置，开箱即用，数据文件 backend/fruit_recognition.db
- mysql ：生产/答辩演示用，需要先执行 init_db.sql 建库
"""
import os
from pathlib import Path
from urllib.parse import quote_plus

# app/core/config.py -> app -> backend
BASE_DIR = Path(__file__).resolve().parents[2]
# backend -> fruit_recognition_web -> fruit-detection（训练脚本与权重所在目录）
PROJECT_ROOT = BASE_DIR.parent.parent


def _load_env(path: Path) -> None:
    """极简 .env 解析：KEY=VALUE，忽略空行与 # 注释，不覆盖已存在的环境变量。"""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_env(BASE_DIR / ".env")


class Settings:
    def __init__(self) -> None:
        self.app_name = os.getenv("APP_NAME", "识果乐园 · 水果图像识别系统")
        self.version = os.getenv("APP_VERSION", "1.0.0")
        self.host = os.getenv("HOST", "127.0.0.1")
        self.port = int(os.getenv("PORT", "8008"))

        # 鉴权
        self.secret_key = os.getenv("SECRET_KEY", "fruit-recognition-dev-secret-change-me")
        self.token_expire_hours = int(os.getenv("TOKEN_EXPIRE_HOURS", "72"))

        # 跨域：前端 dev server 默认 5173
        raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        self.cors_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

        # 数据库
        self.db_engine = os.getenv("DB_ENGINE", "sqlite").strip().lower()
        self.db_host = os.getenv("DB_HOST", "127.0.0.1")
        self.db_port = os.getenv("DB_PORT", "3306")
        self.db_user = os.getenv("DB_USER", "root")
        self.db_password = os.getenv("DB_PASSWORD", "")
        self.db_name = os.getenv("DB_NAME", "fruit_recognition")
        self.db_echo = os.getenv("DB_ECHO", "false").lower() == "true"

        # 上传文件
        self.media_dir = BASE_DIR / "media"
        self.upload_dir = self.media_dir / "uploads"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "10"))
        self.media_url = "/media"

        # 推理
        self.weights_dir = PROJECT_ROOT / "models"
        self.comparison_csv = PROJECT_ROOT / "models_comparison.csv"
        self.default_model = os.getenv("DEFAULT_MODEL", "resnet18")

        # 初始化时创建的账号
        self.admin_username = os.getenv("ADMIN_USERNAME", "admin")
        self.admin_password = os.getenv("ADMIN_PASSWORD", "admin123")
        self.demo_username = os.getenv("DEMO_USERNAME", "demo")
        self.demo_password = os.getenv("DEMO_PASSWORD", "demo123")

    @property
    def sqlalchemy_url(self) -> str:
        if self.db_engine == "mysql":
            pwd = quote_plus(self.db_password)
            return (
                f"mysql+pymysql://{self.db_user}:{pwd}@{self.db_host}:{self.db_port}"
                f"/{self.db_name}?charset=utf8mb4"
            )
        return f"sqlite:///{(BASE_DIR / 'fruit_recognition.db').as_posix()}"


settings = Settings()
