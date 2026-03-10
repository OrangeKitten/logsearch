"""
API 依赖注入
"""
from fastapi import Depends, UploadFile, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pathlib import Path

from app.core.database import get_db
from app.core.config import settings


def validate_uploaded_files(files: List[UploadFile]) -> List[UploadFile]:
    """
    验证上传的文件

    Args:
        files: 上传的文件列表

    Returns:
        验证通过的文件列表

    Raises:
        HTTPException: 文件验证失败
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="至少需要上传一个日志文件"
        )

    for file in files:
        # 检查文件扩展名
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件类型: {file_ext}，允许的类型: {settings.ALLOWED_EXTENSIONS}"
            )

        # 检查文件大小（注意：UploadFile 需要读取才能知道大小，这里简化处理）
        # 实际大小检查会在保存文件时进行

    return files


def get_current_user():
    """
    获取当前用户（未来实现认证时使用）
    现在返回 None（无认证）
    """
    return None
