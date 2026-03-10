"""
文件上传服务
"""
from fastapi import UploadFile
from pathlib import Path
from typing import List
import shutil
import uuid

from app.core.config import settings


class FileService:
    """文件上传/下载服务"""

    @staticmethod
    async def save_uploaded_files(
        task_id: str,
        files: List[UploadFile]
    ) -> List[Dict[str, any]]:
        """
        保存上传的文件

        Args:
            task_id: 任务 ID
            files: 上传的文件列表

        Returns:
            保存的文件信息列表
        """
        # 创建任务专属目录
        task_upload_dir = settings.UPLOAD_DIR / task_id
        task_upload_dir.mkdir(parents=True, exist_ok=True)

        saved_files = []

        for file in files:
            # 生成唯一文件名（保留原始扩展名）
            file_ext = Path(file.filename).suffix
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = task_upload_dir / unique_filename

            # 保存文件
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # 获取文件大小
            file_size = file_path.stat().st_size

            # 检查文件大小
            if file_size > settings.MAX_UPLOAD_SIZE:
                file_path.unlink()  # 删除过大的文件
                raise ValueError(f"文件 {file.filename} 超过最大允许大小 ({settings.MAX_UPLOAD_SIZE} 字节)")

            saved_files.append({
                'original_name': file.filename,
                'saved_name': unique_filename,
                'file_path': str(file_path),
                'file_size': file_size
            })

        return saved_files

    @staticmethod
    def get_file_content(file_path: str) -> str:
        """
        读取文件内容

        Args:
            file_path: 文件路径

        Returns:
            文件内容
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
