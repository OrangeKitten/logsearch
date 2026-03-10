"""
模板管理 API
"""
from fastapi import APIRouter, HTTPException
from typing import List

from app.services.analyzer_service import AnalyzerService
from app.models.schemas import TemplateInfo


router = APIRouter()


@router.get("/templates", response_model=List[TemplateInfo])
def get_templates():
    """
    获取所有可用的分析模板

    返回模板列表，包括名称、标题、描述和分类
    """
    try:
        service = AnalyzerService()
        templates = service.get_templates()

        return [
            TemplateInfo(
                name=t['name'],
                title=t['title'],
                description=t.get('description', ''),
                categories=t.get('categories', [])
            )
            for t in templates
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模板列表失败: {e}")
