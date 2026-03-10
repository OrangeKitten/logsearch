"""
Pydantic 数据模型（API 请求/响应）
"""
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# ===== 任务相关模型 =====

class TaskCreateRequest(BaseModel):
    """创建任务请求"""
    bug_id: str = Field(..., min_length=1, max_length=50, description="Bug ID")
    description: str = Field(..., min_length=1, description="问题描述")
    keywords: List[str] = Field(default_factory=list, description="关键字列表")
    timestamp: Optional[datetime] = Field(None, description="Bug 发生时间")
    time_range_start: Optional[datetime] = Field(None, description="时间范围开始")
    time_range_end: Optional[datetime] = Field(None, description="时间范围结束")
    template: Optional[str] = Field(None, description="模板名称（留空自动选择）")


class TaskResponse(BaseModel):
    """任务响应（简化版，用于列表）"""
    task_id: str
    bug_id: str
    status: TaskStatus
    progress: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskDetailResponse(BaseModel):
    """任务详情响应"""
    task_id: str
    bug_id: str
    description: Optional[str]
    keywords: Optional[List[str]]
    timestamp: Optional[datetime]
    time_range_start: Optional[datetime]
    time_range_end: Optional[datetime]
    template: Optional[str]
    status: TaskStatus
    progress: int
    current_step: Optional[str]
    result_content: Optional[str] = None  # Markdown 内容
    result_path: Optional[str]
    filtered_log_path: Optional[str]
    error: Optional[str]
    created_at: datetime
    updated_at: datetime
    uploaded_files: List["UploadedFileResponse"] = []

    @validator("keywords", pre=True)
    def parse_keywords(cls, v):
        """解析 JSON 字符串为列表"""
        if isinstance(v, str):
            import json
            try:
                return json.loads(v)
            except:
                return []
        return v or []

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """任务列表响应"""
    total: int
    page: int
    page_size: int
    items: List[TaskResponse]


# ===== 上传文件相关模型 =====

class UploadedFileResponse(BaseModel):
    """上传文件响应"""
    id: int
    file_name: str
    file_path: str
    file_size: int
    uploaded_at: datetime

    class Config:
        from_attributes = True


# ===== 模板相关模型 =====

class TemplateInfo(BaseModel):
    """模板信息"""
    name: str
    title: str
    description: Optional[str] = None
    categories: List[str] = []


# ===== WebSocket 消息模型 =====

class ProgressMessage(BaseModel):
    """进度更新消息"""
    type: str = "progress"
    progress: int
    current_step: str


class CompletedMessage(BaseModel):
    """任务完成消息"""
    type: str = "completed"
    result_content: str


class ErrorMessage(BaseModel):
    """错误消息"""
    type: str = "error"
    error: str


# 更新前向引用
TaskDetailResponse.update_forward_refs()
