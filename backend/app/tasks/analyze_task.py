"""
分析任务定义
"""
from celery import Task
import json
import redis

from app.tasks.celery_app import celery_app
from app.services.analyzer_service import AnalyzerService
from app.core.database import SessionLocal
from app.models.database import Task as TaskModel, TaskStatus
from app.core.config import settings


# Redis 客户端（用于发布进度更新）
redis_client = redis.from_url(settings.REDIS_URL)


class AnalyzeTask(Task):
    """自定义任务类，支持进度跟踪"""

    def on_progress(self, task_id: str, progress: int, step: str):
        """
        进度更新回调

        Args:
            task_id: 任务 ID
            progress: 进度百分比（0-100）
            step: 当前步骤描述
        """
        # 更新数据库
        db = SessionLocal()
        try:
            task = db.query(TaskModel).filter(TaskModel.task_id == task_id).first()
            if task:
                task.progress = progress
                task.current_step = step
                task.status = TaskStatus.PROCESSING
                db.commit()

                # 通过 Redis Pub/Sub 推送进度更新
                message = json.dumps({
                    "type": "progress",
                    "progress": progress,
                    "current_step": step
                })
                redis_client.publish(f"task:{task_id}:progress", message)
        finally:
            db.close()


@celery_app.task(bind=True, base=AnalyzeTask, name="analyze_log_task")
def analyze_log_task(self, task_id: str, task_params: dict):
    """
    分析日志任务

    Args:
        task_id: 任务 ID
        task_params: 任务参数
            - bug_id: Bug ID
            - description: 问题描述
            - keywords: 关键字列表
            - timestamp: Bug 发生时间
            - time_range_start: 时间范围开始
            - time_range_end: 时间范围结束
            - log_files: 日志文件路径列表
            - template: 模板名称（可选）
            - use_rag: 是否使用 RAG

    Returns:
        分析结果
    """
    db = SessionLocal()

    try:
        # 更新状态为 processing
        task = db.query(TaskModel).filter(TaskModel.task_id == task_id).first()
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        task.status = TaskStatus.PROCESSING
        task.progress = 0
        task.current_step = "开始分析..."
        db.commit()

        # 执行分析
        service = AnalyzerService()
        result = service.analyze_async(
            **task_params,
            progress_callback=lambda p, s: self.on_progress(task_id, p, s)
        )

        # 更新结果
        task.status = TaskStatus.COMPLETED
        task.progress = 100
        task.current_step = "分析完成"
        task.result_path = result['result_path']
        task.filtered_log_path = result['filtered_log_path']
        db.commit()

        # 发布完成消息
        message = json.dumps({
            "type": "completed",
            "result_content": result['result_content']
        })
        redis_client.publish(f"task:{task_id}:progress", message)

        return result

    except Exception as e:
        # 失败处理
        task = db.query(TaskModel).filter(TaskModel.task_id == task_id).first()
        if task:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            task.current_step = "分析失败"
            db.commit()

            # 发布错误消息
            message = json.dumps({
                "type": "error",
                "error": str(e)
            })
            redis_client.publish(f"task:{task_id}:progress", message)

        raise

    finally:
        db.close()
