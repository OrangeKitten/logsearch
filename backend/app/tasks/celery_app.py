"""
Celery 应用配置
"""
from celery import Celery
from app.core.config import settings


# 创建 Celery 应用
celery_app = Celery(
    "audio_log_analyzer",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.analyze_task"]
)


# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 分钟超时
    worker_prefetch_multiplier=1,  # 禁用预取，确保任务按顺序执行
    worker_max_tasks_per_child=50,  # 每个 worker 执行 50 个任务后重启
)


if __name__ == "__main__":
    celery_app.start()
