"""
SQLAlchemy 数据库模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

from app.core.database import Base


class TaskStatus(str, enum.Enum):
    """任务状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(Base):
    """任务表"""
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(String(36), unique=True, nullable=False, index=True)  # UUID
    bug_id = Column(String(50), nullable=False, index=True)
    description = Column(Text)
    keywords = Column(Text)  # JSON 数组字符串
    timestamp = Column(DateTime, nullable=True)  # Bug 发生时间
    time_range_start = Column(DateTime, nullable=True)
    time_range_end = Column(DateTime, nullable=True)
    template = Column(String(100), nullable=True)

    # 任务状态
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    progress = Column(Integer, default=0)  # 0-100
    current_step = Column(String(200), nullable=True)

    # 结果路径
    result_path = Column(String(500), nullable=True)
    filtered_log_path = Column(String(500), nullable=True)

    # 错误信息
    error = Column(Text, nullable=True)

    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    # 关系
    uploaded_files = relationship("UploadedFile", back_populates="task", cascade="all, delete-orphan")


class UploadedFile(Base):
    """上传文件表"""
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(String(36), ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)  # 字节数
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    task = relationship("Task", back_populates="uploaded_files")
