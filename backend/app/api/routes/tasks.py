"""
任务管理 API
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import uuid
import json
import shutil
from pathlib import Path

from app.core.database import get_db
from app.core.config import settings
from app.models.database import Task as TaskModel, UploadedFile as UploadedFileModel, TaskStatus
from app.models.schemas import (
    TaskCreateRequest,
    TaskResponse,
    TaskDetailResponse,
    TaskListResponse
)
from app.tasks.analyze_task import analyze_log_task


router = APIRouter()


@router.post("/analyze", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis_task(
    bug_id: str = Form(..., description="Bug ID"),
    description: str = Form(..., description="问题描述"),
    keywords: str = Form(default="", description="关键字，逗号分隔"),
    timestamp: Optional[str] = Form(None, description="Bug 发生时间 (ISO 格式)"),
    time_range_start: Optional[str] = Form(None, description="时间范围开始 (ISO 格式)"),
    time_range_end: Optional[str] = Form(None, description="时间范围结束 (ISO 格式)"),
    template: Optional[str] = Form(None, description="模板名称（留空自动选择）"),
    use_rag: bool = Form(False, description="是否使用 RAG 知识检索"),
    log_files: List[UploadFile] = File(..., description="日志文件（支持多个）"),
    db: Session = Depends(get_db)
):
    """
    创建分析任务

    上传日志文件并提交 AI 分析任务。任务将在后台异步处理。
    """
    # 生成任务 ID
    task_id = str(uuid.uuid4())

    # 解析关键字
    keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]

    # 解析时间
    try:
        timestamp_dt = datetime.fromisoformat(timestamp) if timestamp else None
        time_range_start_dt = datetime.fromisoformat(time_range_start) if time_range_start else None
        time_range_end_dt = datetime.fromisoformat(time_range_end) if time_range_end else None
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"时间格式错误: {e}")

    # 创建上传目录
    upload_dir = settings.UPLOAD_DIR / task_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    # 保存上传的文件
    uploaded_file_paths = []
    uploaded_file_records = []

    for log_file in log_files:
        # 检查文件扩展名
        file_ext = Path(log_file.filename).suffix.lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型: {file_ext}。允许的类型: {settings.ALLOWED_EXTENSIONS}"
            )

        # 保存文件
        file_path = upload_dir / log_file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(log_file.file, buffer)

        uploaded_file_paths.append(str(file_path))

        # 记录文件信息
        uploaded_file_records.append(UploadedFileModel(
            task_id=task_id,
            file_name=log_file.filename,
            file_path=str(file_path),
            file_size=file_path.stat().st_size
        ))

    # 创建任务记录
    task = TaskModel(
        task_id=task_id,
        bug_id=bug_id,
        description=description,
        keywords=json.dumps(keyword_list, ensure_ascii=False),
        timestamp=timestamp_dt,
        time_range_start=time_range_start_dt,
        time_range_end=time_range_end_dt,
        template=template,
        status=TaskStatus.PENDING,
        progress=0,
        current_step="等待处理..."
    )

    db.add(task)
    db.add_all(uploaded_file_records)
    db.commit()
    db.refresh(task)

    # 提交 Celery 任务
    task_params = {
        "bug_id": bug_id,
        "description": description,
        "keywords": keyword_list,
        "timestamp": timestamp_dt,
        "time_range_start": time_range_start_dt,
        "time_range_end": time_range_end_dt,
        "log_files": uploaded_file_paths,
        "template": template,
        "use_rag": use_rag
    }

    analyze_log_task.apply_async(args=[task_id, task_params])

    return TaskResponse(
        task_id=task.task_id,
        bug_id=task.bug_id,
        status=task.status,
        progress=task.progress,
        created_at=task.created_at,
        updated_at=task.updated_at
    )


@router.get("/tasks", response_model=TaskListResponse)
def get_task_list(
    page: int = 1,
    page_size: int = 20,
    status_filter: Optional[TaskStatus] = None,
    db: Session = Depends(get_db)
):
    """
    获取任务列表（分页）

    - **page**: 页码（从 1 开始）
    - **page_size**: 每页数量
    - **status**: 状态过滤（可选）
    """
    # 构建查询
    query = db.query(TaskModel)

    if status_filter:
        query = query.filter(TaskModel.status == status_filter)

    # 计算总数
    total = query.count()

    # 分页查询
    tasks = query.order_by(TaskModel.created_at.desc()) \
                 .offset((page - 1) * page_size) \
                 .limit(page_size) \
                 .all()

    return TaskListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[TaskResponse(
            task_id=task.task_id,
            bug_id=task.bug_id,
            status=task.status,
            progress=task.progress,
            created_at=task.created_at,
            updated_at=task.updated_at
        ) for task in tasks]
    )


@router.get("/tasks/{task_id}", response_model=TaskDetailResponse)
def get_task_detail(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    获取任务详情

    返回任务的完整信息，包括分析结果（如果已完成）
    """
    task = db.query(TaskModel).filter(TaskModel.task_id == task_id).first()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 读取分析结果内容（如果已完成）
    result_content = None
    if task.status == TaskStatus.COMPLETED and task.result_path:
        try:
            with open(task.result_path, "r", encoding="utf-8") as f:
                result_content = f.read()
        except Exception as e:
            print(f"读取结果文件失败: {e}")

    return TaskDetailResponse(
        task_id=task.task_id,
        bug_id=task.bug_id,
        description=task.description,
        keywords=json.loads(task.keywords) if task.keywords else [],
        timestamp=task.timestamp,
        time_range_start=task.time_range_start,
        time_range_end=task.time_range_end,
        template=task.template,
        status=task.status,
        progress=task.progress,
        current_step=task.current_step,
        result_content=result_content,
        result_path=task.result_path,
        filtered_log_path=task.filtered_log_path,
        error=task.error,
        created_at=task.created_at,
        updated_at=task.updated_at,
        uploaded_files=task.uploaded_files
    )


@router.get("/tasks/{task_id}/download")
def download_task_result(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    下载任务分析结果（Markdown 文件）
    """
    task = db.query(TaskModel).filter(TaskModel.task_id == task_id).first()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="任务尚未完成")

    if not task.result_path or not Path(task.result_path).exists():
        raise HTTPException(status_code=404, detail="结果文件不存在")

    return FileResponse(
        path=task.result_path,
        media_type="text/markdown",
        filename=f"{task.bug_id}_analysis.md"
    )


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    删除任务

    删除任务记录和相关文件
    """
    task = db.query(TaskModel).filter(TaskModel.task_id == task_id).first()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 删除上传的文件
    upload_dir = settings.UPLOAD_DIR / task_id
    if upload_dir.exists():
        shutil.rmtree(upload_dir)

    # 删除结果文件
    if task.result_path and Path(task.result_path).exists():
        Path(task.result_path).unlink()

    if task.filtered_log_path and Path(task.filtered_log_path).exists():
        Path(task.filtered_log_path).unlink()

    # 删除数据库记录
    db.delete(task)
    db.commit()

    return None
