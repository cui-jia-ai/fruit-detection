-- ============================================================
-- 识果乐园 · 水果图像识别系统 —— MySQL 初始化脚本
-- 用法：mysql -u root -p < init_db.sql
-- 说明：数据表由 SQLAlchemy 在首次启动时自动创建（Base.metadata.create_all），
--       本脚本只负责建库与字符集，保证中文类别名不乱码。
-- ============================================================

CREATE DATABASE IF NOT EXISTS fruit_recognition
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE fruit_recognition;

-- ------------------------------------------------------------
-- 参考表结构（后端启动后会自动创建，此处仅供查看/手工建表使用）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    nickname      VARCHAR(50)  DEFAULT '',
    role          VARCHAR(20)  NOT NULL DEFAULT 'user' COMMENT 'user / admin',
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP,
    last_login    DATETIME     NULL,
    INDEX idx_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS recognition_records (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          NOT NULL,
    filename    VARCHAR(200) DEFAULT '',
    image_url   VARCHAR(300) DEFAULT '',
    predicted   VARCHAR(50)  NOT NULL,
    confidence  FLOAT        DEFAULT 0,
    topk_json   TEXT,
    model_key   VARCHAR(50)  DEFAULT '',
    model_label VARCHAR(80)  DEFAULT '',
    elapsed_ms  FLOAT        DEFAULT 0,
    source      VARCHAR(20)  DEFAULT 'upload' COMMENT 'upload / camera',
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_records_user (user_id),
    INDEX idx_records_created (created_at),
    CONSTRAINT fk_records_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 默认管理员与体验账号由后端首次启动时写入（密码经 PBKDF2 加密，不能直接写明文 SQL）
