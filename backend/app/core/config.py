"""
应用配置管理
"""
from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""

    # 应用基础配置
    APP_NAME: str = "Android Audio Log Analyzer"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False

    # 数据库配置
    DATABASE_URL: str = "sqlite:///./backend/data/app.db"

    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # 文件上传配置
    UPLOAD_DIR: Path = Path("./backend/uploads")
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024  # 500MB
    ALLOWED_EXTENSIONS: set = {".txt", ".log", ".gz", ".md"}

    # 业务逻辑目录
    CONFIG_DIR: Path = Path("./config")
    TEMPLATES_DIR: Path = Path("./templates")
    LOGS_DIR: Path = Path("./logs")
    FILTERED_DIR: Path = Path("./filtered")
    RESULTS_DIR: Path = Path("./results")
    KNOWLEDGE_BASE_DIR: Path = Path("./knowledge_base")
    VECTOR_DB_DIR: Path = Path("./vector_db")

    # CORS 配置
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8080"]

    # JWT 配置（可选，未来添加认证时使用）
    SECRET_KEY: str = "your-secret-key-change-in-production"

    class Config:
        env_file = ".env"
        case_sensitive = True


# 全局设置实例
settings = Settings()


def get_settings() -> Settings:
    """获取配置单例"""
    return settings
