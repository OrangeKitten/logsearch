"""
WebSocket 实时进度推送
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import redis
import json
import asyncio

from app.core.config import settings


router = APIRouter()

# Redis 客户端
redis_client = redis.from_url(settings.REDIS_URL)


@router.websocket("/tasks/{task_id}")
async def websocket_task_progress(websocket: WebSocket, task_id: str):
    """
    WebSocket 连接，实时推送任务进度

    客户端连接后，会持续接收以下类型的消息：
    1. {"type": "progress", "progress": 60, "current_step": "调用 AI 分析..."}
    2. {"type": "completed", "result_content": "..."}
    3. {"type": "error", "error": "错误信息"}
    """
    await websocket.accept()

    # 订阅 Redis 频道
    pubsub = redis_client.pubsub()
    channel = f"task:{task_id}:progress"
    pubsub.subscribe(channel)

    try:
        # 发送连接成功消息
        await websocket.send_json({
            "type": "connected",
            "message": f"已连接到任务 {task_id} 的进度推送"
        })

        # 监听 Redis 消息并转发给客户端
        for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    await websocket.send_json(data)

                    # 如果是完成或错误消息，关闭连接
                    if data.get('type') in ['completed', 'error']:
                        break

                except json.JSONDecodeError:
                    continue

            # 每次循环检查是否有来自客户端的消息（用于检测断开）
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
            except asyncio.TimeoutError:
                pass  # 没有消息，继续监听
            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        print(f"WebSocket 断开连接: {task_id}")
    except Exception as e:
        print(f"WebSocket 错误: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "error": str(e)
            })
        except:
            pass
    finally:
        pubsub.unsubscribe(channel)
        pubsub.close()
        try:
            await websocket.close()
        except:
            pass
