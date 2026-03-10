"""
进度跟踪工具
"""
import redis
import json
from typing import Callable, Optional
import threading

from app.core.config import settings


class ProgressTracker:
    """进度跟踪器（基于 Redis Pub/Sub）"""

    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL)

    @staticmethod
    def publish(task_id: str, progress: int, step: str):
        """
        发布进度更新

        Args:
            task_id: 任务 ID
            progress: 进度百分比
            step: 当前步骤
        """
        redis_client = redis.from_url(settings.REDIS_URL)
        message = json.dumps({
            "type": "progress",
            "progress": progress,
            "current_step": step
        })
        redis_client.publish(f"task:{task_id}:progress", message)

    def subscribe(self, task_id: str, callback: Callable[[dict], None]):
        """
        订阅任务进度

        Args:
            task_id: 任务 ID
            callback: 回调函数，接收解析后的消息字典
        """
        pubsub = self.redis_client.pubsub()
        pubsub.subscribe(f"task:{task_id}:progress")

        for message in pubsub.listen():
            if message['type'] == 'message':
                data = json.loads(message['data'])
                callback(data)

                # 如果任务完成或失败，停止监听
                if data.get('type') in ['completed', 'error']:
                    pubsub.unsubscribe()
                    break
