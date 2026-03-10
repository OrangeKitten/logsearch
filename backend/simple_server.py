"""
简化版 FastAPI 服务器 - 用于测试，不依赖 Redis 和 Celery
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pathlib import Path
import uuid
import shutil
import sys
import os
from datetime import datetime, timedelta
import threading
from concurrent.futures import ThreadPoolExecutor

# 设置 UTF-8 编码，避免 Windows GBK 编码问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    # 设置环境变量
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# 添加 src 目录到路径，以便导入 CLI 模块
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

app = FastAPI(
    title="Android Audio Log Analyzer - Simple Test",
    version="2.0.0-simple",
    description="简化测试版 - 不依赖 Redis"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源（包括 file://）
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 目录配置
UPLOAD_DIR = Path("./backend/uploads")
FILTERED_DIR = Path("./filtered")
RESULTS_DIR = Path("./results")

# 确保目录存在
for dir_path in [UPLOAD_DIR, FILTERED_DIR, RESULTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# 简单的内存任务存储
tasks_db = {}

# 线程池，用于异步处理分析任务（最多同时处理 3 个任务）
executor = ThreadPoolExecutor(max_workers=3)

# 线程锁，保护任务状态更新
task_lock = threading.Lock()


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "Android Audio Log Analyzer (Simple Test)",
        "version": "2.0.0-simple",
        "status": "running",
        "docs": "/docs",
        "web_ui": "/test_ui_network.html",
        "note": "This is a simplified version without Redis/Celery"
    }


@app.get("/test_ui_network.html")
async def serve_network_ui():
    """提供网络版测试界面"""
    # 使用相对于 simple_server.py 的路径
    html_file = Path(__file__).parent / "test_ui_network.html"
    if not html_file.exists():
        raise HTTPException(status_code=404, detail=f"测试界面文件不存在: {html_file}")

    # 读取 HTML 内容并直接返回，避免浏览器下载
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html_content)


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.get("/api/templates")
async def list_templates():
    """获取模板列表"""
    templates_dir = Path("../templates")
    if not templates_dir.exists():
        return {"templates": []}

    templates = []
    for file in templates_dir.glob("*.md"):
        if file.name != "bug_input_template.md":
            templates.append({
                "name": file.stem,
                "display_name": file.stem.replace("_", " ").title(),
                "path": str(file)
            })

    return {"templates": templates}


def process_analysis_task(task_id: str):
    """后台处理分析任务"""
    task = tasks_db.get(task_id)
    if not task:
        return

    try:
        # 更新状态为处理中
        with task_lock:
            task["status"] = "processing"
            task["progress"] = 0
            task["updated_at"] = datetime.now().isoformat()

        # 获取任务参数
        bug_id = task["bug_id"]
        description = task["description"]
        keyword_list = task["keywords"]
        time_range = task.get("time_range", {'start': None, 'end': None})
        template = task["template"]
        use_rag = task["use_rag"]
        uploaded_file_paths = task["log_files"]

        # 导入 CLI 模块
        # 导入 CLI 模块
        from config_manager import Config
        from input_parser import BugInfo
        from log_filter import LogFilter
        from template_manager import TemplateManager
        from ai_client import AIClient
        from result_generator import ResultGenerator

        # 更新进度：开始分析
        with task_lock:
            task["progress"] = 10
            task["updated_at"] = datetime.now().isoformat()

        # 1. 创建 BugInfo 对象
        bug_info = BugInfo()
        bug_info.bug_id = bug_id
        bug_info.description = description
        bug_info.keywords = keyword_list
        bug_info.timestamp = time_range.get('start') if time_range else None
        bug_info.time_range = time_range
        bug_info.log_files = uploaded_file_paths

        with task_lock:
            task["progress"] = 20
            task["updated_at"] = datetime.now().isoformat()

        # 2. 过滤日志
        config = Config()

        # 合并默认关键字和用户关键字
        # 如果没有关键字，不过滤（返回所有日志）
        default_keywords = config.get('log.default_keywords', [])
        keywords = list(set(default_keywords + keyword_list))

        # 调试信息
        print(f"[DEBUG] 用户关键字: {keyword_list}")
        print(f"[DEBUG] 默认关键字: {default_keywords}")
        print(f"[DEBUG] 合并后关键字: {keywords}")

        # 如果没有提供任何关键字，使用空列表（表示不过滤，返回所有日志）
        log_filter = LogFilter(
            keywords=keywords if keywords else [],
            time_range=time_range
        )

        # 生成过滤后的日志文件路径
        filtered_path = FILTERED_DIR / f"{bug_id}_filtered.md"

        # 过滤日志文件
        filtered_log = log_filter.filter_log_files(
            uploaded_file_paths,
            str(filtered_path)
        )

        with task_lock:
            task["progress"] = 40
            task["updated_at"] = datetime.now().isoformat()

        # 3. 选择模板 / RAG 知识检索
        template_content = ""
        rag_results = []
        rag_context = ""

        if use_rag:
            # 启用 RAG 时，从知识库检索相关知识
            try:
                from rag_knowledge_base import RAGKnowledgeBase

                rag_config = config.get('rag', {})
                rag = RAGKnowledgeBase(
                    knowledge_base_dir=rag_config.get('knowledge_base_dir', './knowledge_base'),
                    templates_dir='./templates',
                    persist_dir=rag_config.get('vector_db_dir', './vector_db'),
                    embedding_model=rag_config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2'),
                    debug=True
                )

                # 检索相关知识
                query = f"{description}"
                top_k = rag_config.get('top_k', 3)
                rag_results = rag.retrieve(query, top_k=top_k)

                # 构建 RAG 上下文
                if rag_results:
                    rag_context = "\n\n".join([
                        f"### 相关知识 {i+1} (相似度: {r['similarity_score']:.4f})\n来源: {r['metadata'].get('source', '未知')}\n类型: {r['metadata'].get('type', '未知')}\n\n{r['content']}"
                        for i, r in enumerate(rag_results)
                    ])

                print(f"[DEBUG] RAG 检索完成，找到 {len(rag_results)} 条相关知识")

            except Exception as e:
                import traceback
                error_detail = traceback.format_exc()
                print(f"[WARN] RAG 检索失败: {e}")
                print(f"[DEBUG] 详细错误:\n{error_detail}")
                rag_results = []
                rag_context = ""

        elif template:
            # 用户明确选择了模板，加载模板内容
            template_manager = TemplateManager(str(Path("../templates")))
            template_content = template_manager.load_template(template)
        else:
            # 未选择模板且未启用 RAG，不使用模板（让 AI 自由分析）
            template_content = ""

        with task_lock:
            task["progress"] = 60
            task["updated_at"] = datetime.now().isoformat()

        # 4. 调用 AI 分析
        ai_config = config.ai_config
        ai_client = AIClient(config=ai_config)

        with task_lock:
            task["progress"] = 70
            task["updated_at"] = datetime.now().isoformat()

        # 构建分析提示
        timestamp_str = "未指定"
        if time_range.get('start'):
            timestamp_str = time_range['start'].strftime('%Y-%m-%d %H:%M:%S')

        # 保存输入数据到文件，方便调试
        debug_dir = Path("./debug")
        debug_dir.mkdir(parents=True, exist_ok=True)
        debug_file = debug_dir / f"{bug_id}_ai_input_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        # 构建 RAG 调试信息
        rag_debug_info = ""
        if use_rag and rag_results:
            rag_debug_info = f"\n{'='*80}\nRAG 检索结果\n{'='*80}\n"
            rag_debug_info += f"检索查询: {description}\n"
            rag_debug_info += f"检索到 {len(rag_results)} 条相关知识:\n\n"
            for i, result in enumerate(rag_results, 1):
                rag_debug_info += f"--- 知识 {i} ---\n"
                rag_debug_info += f"相似度分数: {result['similarity_score']:.4f}\n"
                rag_debug_info += f"来源: {result['metadata'].get('source', '未知')}\n"
                rag_debug_info += f"类型: {result['metadata'].get('type', '未知')}\n"
                rag_debug_info += f"内容:\n{result['content']}\n\n"
        elif use_rag and not rag_results:
            rag_debug_info = f"\n{'='*80}\nRAG 检索结果\n{'='*80}\n未检索到相关知识（可能是知识库为空或检索失败）\n\n"

        debug_content = f"""
{'='*80}
AI 输入数据调试信息
{'='*80}

Bug ID: {bug_id}
描述: {description}
关键字: {keyword_list}
Bug 发生时间: {timestamp_str}
时间范围: {time_range}
模板: {template if template else '未使用'}
使用 RAG: {use_rag}
日志文件: {uploaded_file_paths}
{rag_debug_info}
{'='*80}
过滤后的日志内容
{'='*80}
{filtered_log}

{'='*80}
模板内容
{'='*80}
{template_content if template_content else '未使用模板'}

"""

        with open(debug_file, 'w', encoding='utf-8') as f:
            f.write(debug_content)

        print(f"[DEBUG] AI 输入数据已保存到: {debug_file}")

        # 调用实际的 AI 分析
        prompt = ai_client.build_prompt(
            bug_description=description,
            timestamp=timestamp_str,
            analysis_template=template_content if template_content else rag_context,
            filtered_log=filtered_log
        )
        analysis_result = ai_client.analyze(prompt)

        with task_lock:
            task["progress"] = 90
            task["updated_at"] = datetime.now().isoformat()

        # 5. 生成结果文件
        result_generator = ResultGenerator(str(RESULTS_DIR))
        result_markdown = result_generator.generate_result(
            bug_id=bug_id,
            bug_description=description,
            ai_response=analysis_result,
            model_name=config.get('ai.model', 'deepseek-reasoner')
        )

        # 获取生成的文件路径（从 results_dir 中查找最新的文件）
        result_files = list(RESULTS_DIR.glob(f"{bug_id}_analysis_*.md"))
        result_file = str(result_files[-1]) if result_files else None

        # 完成
        with task_lock:
            task["status"] = "completed"
            task["progress"] = 100
            task["result"] = analysis_result
            task["filtered_log"] = str(filtered_path)
            task["result_file"] = result_file
            task["updated_at"] = datetime.now().isoformat()

    except Exception as e:
        import traceback
        with task_lock:
            task["status"] = "failed"
            task["error"] = str(e)
            task["error_detail"] = traceback.format_exc()
            task["updated_at"] = datetime.now().isoformat()


@app.post("/api/analyze")
async def create_analysis_task(
    bug_id: str = Form(...),
    description: str = Form(...),
    keywords: str = Form(default=""),
    bug_time: str = Form(default=""),
    time_range_minutes: int = Form(default=5),
    template: str = Form(None),
    use_rag: bool = Form(False),
    log_files: list[UploadFile] = File(...)
):
    """创建分析任务（异步处理）"""

    # 生成任务 ID
    task_id = str(uuid.uuid4())

    # 解析关键字（使用空格分隔）
    keyword_list = [k.strip() for k in keywords.split() if k.strip()]

    # 解析时间范围
    time_range = {'start': None, 'end': None}
    if bug_time:
        try:
            bug_time = bug_time.strip()

            # 解析用户输入的时间
            # 支持格式：
            # 1. MM-DD HH:MM:SS (例如: 01-23 14:09:08)
            # 2. YYYY-MM-DD HH:MM:SS (例如: 2026-01-23 14:09:08)
            # 3. HH:MM:SS (仅时间，使用今天日期)

            center_time = None

            # 尝试解析完整格式 YYYY-MM-DD HH:MM:SS
            if bug_time.count('-') == 2 and bug_time.count(':') >= 2:
                # 格式: YYYY-MM-DD HH:MM:SS
                center_time = datetime.strptime(bug_time.split('.')[0], "%Y-%m-%d %H:%M:%S")
            elif bug_time.count('-') == 1 and bug_time.count(':') >= 2:
                # 格式: MM-DD HH:MM:SS
                bug_time_str = f"2026-{bug_time.split('.')[0]}"
                center_time = datetime.strptime(bug_time_str, "%Y-%m-%d %H:%M:%S")
            elif bug_time.count(':') >= 2 and '-' not in bug_time:
                # 格式: HH:MM:SS (仅时间)
                today = datetime.now().strftime("%Y-%m-%d")
                bug_time_str = f"{today} {bug_time.split('.')[0]}"
                center_time = datetime.strptime(bug_time_str, "%Y-%m-%d %H:%M:%S")

            if center_time:
                time_range['start'] = center_time - timedelta(minutes=time_range_minutes)
                time_range['end'] = center_time + timedelta(minutes=time_range_minutes)
                print(f"[DEBUG] Bug 发生时间: {center_time}")
                print(f"[DEBUG] 时间范围: {time_range['start']} 到 {time_range['end']}")
            else:
                print(f"[WARN] 无法识别的时间格式: {bug_time}")
                time_range = {'start': None, 'end': None}

        except Exception as e:
            print(f"[WARN] 时间解析失败: {e}")
            time_range = {'start': None, 'end': None}

    # 创建上传目录
    upload_dir = UPLOAD_DIR / task_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    # 保存上传的文件
    uploaded_file_paths = []

    for log_file in log_files:
        file_path = upload_dir / log_file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(log_file.file, buffer)
        uploaded_file_paths.append(str(file_path))

    # 创建任务记录（初始状态为 pending）
    task = {
        "task_id": task_id,
        "bug_id": bug_id,
        "description": description,
        "keywords": keyword_list,
        "bug_time": bug_time,
        "time_range_minutes": time_range_minutes,
        "time_range": time_range,
        "template": template,
        "use_rag": use_rag,
        "log_files": uploaded_file_paths,
        "status": "pending",
        "progress": 0,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "result": None,
        "error": None
    }

    with task_lock:
        tasks_db[task_id] = task

    # 提交到线程池异步执行
    executor.submit(process_analysis_task, task_id)

    # 立即返回，不等待处理完成
    return {
        "task_id": task_id,
        "status": "pending",
        "message": "任务已创建，正在后台处理"
    }


@app.get("/api/tasks")
async def list_tasks():
    """获取任务列表"""
    tasks_list = [
        {
            "task_id": task_id,
            "bug_id": task["bug_id"],
            "status": task["status"],
            "progress": task["progress"],
            "created_at": task["created_at"]
        }
        for task_id, task in sorted(
            tasks_db.items(),
            key=lambda x: x[1]["created_at"],
            reverse=True
        )
    ]

    return {
        "tasks": tasks_list,
        "total": len(tasks_list)
    }


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str):
    """获取任务详情"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="任务不存在")

    return tasks_db[task_id]


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str):
    """删除任务"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 删除上传的文件
    upload_dir = UPLOAD_DIR / task_id
    if upload_dir.exists():
        shutil.rmtree(upload_dir)

    # 从数据库删除
    del tasks_db[task_id]

    return {"message": "任务已删除"}


@app.get("/api/files/{file_path:path}")
async def get_file(file_path: str):
    """下载文件"""
    file_path = Path(file_path)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type='text/markdown'
    )


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("Starting Simple Test Server...")
    print("API Docs: http://localhost:8000/docs")
    print("Note: This is a simplified version without Redis")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)
