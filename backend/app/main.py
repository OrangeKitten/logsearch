"""
FastAPI 应用主入口
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from app.core.config import settings
from app.core.database import init_db
from app.api.routes import tasks, templates, websocket as ws


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("=" * 60)
    print(f"{settings.APP_NAME} v{settings.APP_VERSION}")
    print("=" * 60)

    # 确保必要的目录存在
    for dir_path in [
        settings.UPLOAD_DIR,
        settings.FILTERED_DIR,
        settings.RESULTS_DIR,
        settings.KNOWLEDGE_BASE_DIR,
        settings.VECTOR_DB_DIR,
        Path("./backend/data"),
    ]:
        dir_path.mkdir(parents=True, exist_ok=True)

    # 初始化数据库
    print("初始化数据库...")
    init_db()

    print("应用启动完成！")
    print(f"Swagger 文档: http://localhost:8000/docs")
    print("=" * 60)

    yield

    # 关闭时执行
    print("应用正在关闭...")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于 AI 的 Android Audio 日志智能分析系统 - Web API",
    lifespan=lifespan,
)


# ===== 中间件配置 =====

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    if settings.DEBUG:
        import traceback
        error_detail = traceback.format_exc()
    else:
        error_detail = str(exc)

    return JSONResponse(
        status_code=500,
        content={
            "detail": "服务器内部错误",
            "error": error_detail if settings.DEBUG else str(exc)
        }
    )


# ===== 路由注册 =====

app.include_router(tasks.router, prefix="/api", tags=["任务管理"])
app.include_router(templates.router, prefix="/api", tags=["模板管理"])
app.include_router(ws.router, prefix="/ws", tags=["WebSocket"])


# ===== 静态文件服务（可选，用于前端部署） =====

# 如果前端构建文件存在，提供静态文件服务
frontend_dist = Path("./frontend/dist")
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")


# ===== 根路径 =====

@app.get("/")
async def root():
    """根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    from pathlib import Path

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
