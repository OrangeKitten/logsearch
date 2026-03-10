# Android Audio 日志分析系统 - Web 应用代码流程

> 说明：本文档主要介绍 **Web 方式（浏览器调用）** 的代码流程

---

## 1. 系统架构概览

用户通过本地启动服务后使用浏览器访问：

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户浏览器                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ TaskList.vue │→ │ CreateTask.vue│→ │ TaskDetail.vue      │  │
│  │ (任务列表)    │  │ (创建任务)    │  │ (任务详情+实时进度)   │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘  │
│         │                 │                      │              │
│         └─────────────────┼──────────────────────┘              │
│                           │ HTTP/WebSocket                      │
└───────────────────────────┼────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI 后端 (Port 8000)                      │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  API Routes                                              │    │
│  │  ├── POST /api/analyze        (创建分析任务)              │    │
│  │  ├── GET  /api/tasks          (任务列表)                  │    │
│  │  ├── GET  /api/tasks/{id}     (任务详情)                  │    │
│  │  ├── GET  /api/templates      (模板列表)                  │    │
│  │  └── WS  /ws/tasks/{id}       (实时进度)                  │    │
│  └─────────────────────────────────────────────────────────┘    │
│                                                                 │
│  ┌──────────────────┐    ┌──────────────────────────────────┐   │
│  │ AnalyzerService  │───→│ 复用 CLI 模块 (src/)              │   │
│  │ (核心分析服务)     │    │                                   │   │
│  └──────────────────┘    └──────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │ Task Queue
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              Celery Worker (异步任务处理)                        │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ analyze_log_task                                        │    │
│  │  1. 解析 Bug 信息                                         │    │
│  │  2. 过滤日志文件                                           │    │
│  │  3. RAG 检索 (可选)                                        │    │
│  │ 4. 构建 Prompt                                            │    │
│  │ 5. 调用 AI API                                            │    │
│  │ 6. 生成报告                                               │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. 完整请求流程时序图

```
用户浏览器                                          FastAPI 后端                              Celery Worker                            CLI 模块
   │                                                  │                                         │                                    │
   │  1. 访问首页 /                                     │                                         │                                    │
   │─────────────────────────────────────────────────→│                                         │                                    │
   │                                                  │  GET /api/tasks                          │                                    │
   │                                                  │────────────────────────────────────────→│                                    │
   │                                                  │                                         │                            [SQLite DB]
   │                                                  │←─────────────────────────────────────────│                                    │
   │←─────────────────────────────────────────────────│                                         │                                    │
   │                                                  │                                         │                                    │
   │  2. 点击"创建任务" → /create                       │                                         │                                    │
   │                                                  │                                         │                                    │
   │  3. 填写表单 + 上传日志文件                         │                                         │                                    │
   │       ↓                                           │                                         │                                    │
   │  4. POST /api/analyze (FormData)                  │                                         │                                    │
   │─────────────────────────────────────────────────→│                                         │                                    │
   │                                                  │  解析 multipart/form-data                │                                    │
   │                                                  │       ↓                                  │                                    │
   │                                                  │  保存上传文件到 uploads/{task_id}/       │                                    │
   │                                                  │       ↓                                  │                                    │
   │                                                  │  创建 TaskModel (status=PENDING)         │                                    │
   │                                                  │       ↓                                  │                                    │
   │                                                  │  analyze_log_task.apply_async()          │                                    │
   │                                                  │────────────────────────────────────────═→ │
   │                                                  │                                         │  接收任务                           │
   │  5. 返回 TaskResponse (task_id, status)           │                                         │       ↓                            │
   │←─────────────────────────────────────────────────│  更新状态: PROCESSING                   │  更新数据库                         │
   │                                                  │                                         │       ↓                            │
   │  6. 跳转 /tasks/{task_id}                         │                                         │                                    │
   │─────────────────────────────────────────────────→│  GET /api/tasks/{task_id}                │                                    │
   │                                                  │←─────────────────────────────────────────│                                    │
   │←─────────────────────────────────────────────────│                                         │                                    │
   │                                                  │                                         │                                    │
   │  7. 建立 WebSocket 连接                            │                                         │                                    │
   │  ws://localhost:8000/ws/tasks/{task_id}          │                                         │                                    │
   │─────────────────────────────────────────────────→│  WebSocket 连接                         │                                    │
   │                                                  │←─────────────────────────────────────────│                                    │
   │                                                  │                                         │                                    │
   │                                                  │                                         │  【开始执行分析】                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=5%, "解析 Bug 信息"      │  [input_parser.py]
   │                                                  │←─────────────────────────────────────────│  BugInfo()
   │  {type: "progress", progress: 5, ...}            │                                         │                                    │
   │←─────────────────────────────────────────────────│                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │                                         │  [log_filter.py]
   │                                                  │  回调: progress=10%, "过滤日志"          │  filter_log_file()
   │                                                  │←─────────────────────────────────────────│                                    │
   │  {type: "progress", progress: 10, ...}           │                                         │                                    │
   │←─────────────────────────────────────────────────│                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │                                         │  [config_manager.py]
   │                                                  │                                         │  读取配置                           │
   │                                                  │                                         │                                    │
   │  ... (实时进度更新) ...                           │  回调: progress=30%, "日志过滤完成"      │                                    │
   │                                                  │←─────────────────────────────────────────│                                    │
   │←─────────────────────────────────────────────────│                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=40%, "RAG 检索"         │  [rag_knowledge_base.py]
   │                                                  │←─────────────────────────────────────────│  retrieve()
   │                                                  │                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=55%, "加载模板"          │  [template_manager.py]
   │                                                  │←─────────────────────────────────────────│  load_template()
   │                                                  │                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=60%, "构建 Prompt"      │  [ai_client.py]
   │                                                  │←─────────────────────────────────────────│  build_prompt()
   │                                                  │                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=70%, "调用 AI 分析"      │  [ai_client.py]
   │                                                  │←─────────────────────────────────────────│  analyze()
   │                                                  │                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=95%, "生成报告"          │  [result_generator.py]
   │                                                  │←─────────────────────────────────────────│  generate_result()
   │                                                  │                                         │                                    │
   │                                                  │                                         │       ↓                            │
   │                                                  │  回调: progress=100%, "完成"             │  写入 results/
   │                                                  │←─────────────────────────────────────────│                                    │
   │  {type: "completed", result_content: ...}        │                                         │                                    │
   │←─────────────────────────────────────────────────│                                         │                                    │
   │                                                  │                                         │                                    │
   │  8. 渲染 Markdown 结果                             │                                         │                                    │
   │     [MarkdownViewer.vue]                          │                                         │                                    │
```

---

## 3. 文件调用关系图

### 3.1 前端文件 (Vue 3) - 使用的文件

| 文件 | 用途 | 调用关系 |
|------|------|----------|
| [frontend/src/main.js](frontend/src/main.js) | Vue 应用入口 | 加载 ElementPlus, Router |
| [frontend/src/App.vue](frontend/src/App.vue) | 主布局组件 | 包含导航栏、路由出口 |
| [frontend/src/router/index.js](frontend/src/router/index.js) | 路由配置 | 定义 /, /create, /tasks/:id |
| [frontend/src/views/TaskList.vue](frontend/src/views/TaskList.vue) | 任务列表页 | 调用 api.getTaskList() |
| [frontend/src/views/CreateTask.vue](frontend/src/views/CreateTask.vue) | 创建任务页 | 调用 api.createTask() |
| [frontend/src/views/TaskDetail.vue](frontend/src/views/TaskDetail.vue) | 任务详情页 | 调用 api.getTaskDetail() + WebSocket |
| [frontend/src/api/index.js](frontend/src/api/index.js) | API 客户端 | 封装 HTTP 请求 |
| [frontend/src/api/websocket.js](frontend/src/api/websocket.js) | WebSocket 客户端 | 实时进度监听 |
| [frontend/src/components/FileUpload.vue](frontend/src/components/FileUpload.vue) | 文件上传组件 | 拖拽上传 |
| [frontend/src/components/MarkdownViewer.vue](frontend/src/components/MarkdownViewer.vue) | Markdown 渲染 | markdown-it 渲染 |

### 3.2 后端文件 (FastAPI) - 使用的文件

| 文件 | 用途 | 调用关系 |
|------|------|----------|
| [backend/app/main.py](backend/app/main.py) | FastAPI 应用入口 | 加载路由、中间件 |
| [backend/app/api/routes/tasks.py](backend/app/api/routes/tasks.py) | 任务 API | POST /api/analyze, GET /api/tasks |
| [backend/app/api/routes/templates.py](backend/app/api/routes/templates.py) | 模板 API | GET /api/templates |
| [backend/app/api/routes/websocket.py](backend/app/api/routes/websocket.py) | WebSocket 路由 | /ws/tasks/{id} |
| [backend/app/services/analyzer_service.py](backend/app/services/analyzer_service.py) | **核心分析服务** | 复用 src/ 下所有 CLI 模块 |
| [backend/app/tasks/analyze_task.py](backend/app/tasks/analyze_task.py) | Celery 异步任务 | 调用 AnalyzerService |
| [backend/app/tasks/celery_app.py](backend/app/tasks/celery_app.py) | Celery 配置 | Redis broker |
| [backend/app/models/database.py](backend/app/models/database.py) | SQLAlchemy 模型 | Task, UploadedFile |
| [backend/app/models/schemas.py](backend/app/models/schemas.py) | Pydantic 模型 | 请求/响应 DTO |
| [backend/app/core/config.py](backend/app/core/config.py) | 配置管理 | 环境变量读取 |
| [backend/app/core/database.py](backend/app/core/database.py) | 数据库连接 | SQLAlchemy session |

### 3.3 CLI 模块 (src/) - 后端复用

| 文件 | 用途 | 被谁调用 |
|------|------|----------|
| [src/config_manager.py](src/config_manager.py) | YAML 配置加载 | AnalyzerService.__init__ |
| [src/input_parser.py](src/input_parser.py) | Bug 信息解析 | AnalyzerService.analyze_async |
| [src/log_filter.py](src/log_filter.py) | 日志过滤 | AnalyzerService.analyze_async |
| [src/template_manager.py](src/template_manager.py) | 模板管理 | AnalyzerService + Templates API |
| [src/ai_client.py](src/ai_client.py) | AI API 调用 | AnalyzerService.analyze_async |
| [src/rag_knowledge_base.py](src/rag_knowledge_base.py) | RAG 知识检索 | AnalyzerService.analyze_async (可选) |
| [src/result_generator.py](src/result_generator.py) | 报告生成 | AnalyzerService.analyze_async |

---

## 4. 核心流程详解

### 4.1 任务创建流程

```
CreateTask.vue
       │
       ▼ FormData
POST /api/analyze (FastAPI)
       │
       ├── 解析 multipart/form-data
       ├── 保存上传文件 → backend/uploads/{uuid}/
       ├── 创建 TaskModel (status=PENDING)
       ├── celery_task.apply_async() → Redis
       │
       ▼ 返回 TaskResponse
TaskDetail.vue
       │
       ├── GET /api/tasks/{id}
       └── WebSocket 连接 /ws/tasks/{id}
```

### 4.2 异步分析流程 (Celery Worker)

```
analyze_log_task (Celery Worker)
       │
       ├── status = PROCESSING
       │
       ├── progress_callback(5%) → "解析 Bug 信息"
       │    └── BugInfo = input_parser.BugInfo(...)
       │
       ├── progress_callback(10%) → "过滤日志"
       │    └── LogFilter.filter_log_file()
       │
       ├── progress_callback(30%) → "日志过滤完成"
       │    └── 获取统计信息
       │
       ├── progress_callback(40%) → "RAG 检索" (如果启用)
       │    └── RAGKnowledgeBase.retrieve()
       │
       ├── progress_callback(55%) → "加载模板"
       │    └── TemplateManager.load_template()
       │
       ├── progress_callback(60%) → "构建 Prompt"
       │    └── AIClient.build_prompt()
       │
       ├── progress_callback(70%) → "调用 AI 分析"
       │    └── AIClient.analyze() → OpenAI/DeepSeek/Claude
       │
       ├── progress_callback(95%) → "生成报告"
       │    └── ResultGenerator.generate_result()
       │
       ├── progress_callback(100%) → "完成"
       ├── status = COMPLETED
       └── 写入 results/{bug_id}_analysis_{ts}.md
```

### 4.3 实时进度流程

```
Celery Worker                              Redis                         FastAPI WS                   Vue Frontend
     │                                        │                              │                            │
     │ progress_callback(30%, "过滤中")        │                              │                            │
     │─────────────publish(task:xxx:progress)→│                              │                            │
     │                                        │←────────────────subscribe()─│                            │
     │                                        │                              │ {type:"progress",...}       │
     │                                        │                              │──────────────────────────→│
     │                                        │                              │                            │ 更新进度条
```

---

## 5. API 接口汇总

### 任务管理

| 方法 | 路径 | 说明 | 请求体 |
|------|------|------|--------|
| POST | `/api/analyze` | 创建分析任务 | FormData (bug_id, description, files...) |
| GET | `/api/tasks` | 获取任务列表 | ?page=1&page_size=10&status=processing |
| GET | `/api/tasks/{task_id}` | 获取任务详情 | - |
| GET | `/api/tasks/{task_id}/download` | 下载结果文件 | - |
| DELETE | `/api/tasks/{task_id}` | 删除任务 | - |

### 模板管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/templates` | 获取可用模板列表 |

### WebSocket

| 路径 | 说明 |
|------|------|
| `/ws/tasks/{task_id}` | 实时任务进度 (progress/completed/error) |

---

## 6. 文件存储结构

```
logsearch/
├── frontend/
│   ├── src/
│   │   ├── main.js              ← Vue 入口
│   │   ├── App.vue              ← 主布局
│   │   ├── router/index.js      ← 路由配置
│   │   ├── views/
│   │   │   ├── TaskList.vue     ← 任务列表
│   │   │   ├── CreateTask.vue   ← 创建任务
│   │   │   └── TaskDetail.vue   ← 任务详情+WebSocket
│   │   ├── api/
│   │   │   ├── index.js         ← HTTP 客户端
│   │   │   └── websocket.js     ← WebSocket 客户端
│   │   └── components/
│   │       ├── FileUpload.vue   ← 文件上传
│   │       └── MarkdownViewer.vue ← Markdown 渲染
│   └── dist/                    ← 构建输出
│
├── backend/
│   ├── app/
│   │   ├── main.py              ← FastAPI 入口
│   │   ├── api/routes/
│   │   │   ├── tasks.py         ← 任务 API
│   │   │   ├── templates.py     ← 模板 API
│   │   │   └── websocket.py     ← WebSocket
│   │   ├── services/
│   │   │   └── analyzer_service.py ← ★ 核心服务 (调用 src/)
│   │   ├── tasks/
│   │   │   ├── celery_app.py    ← Celery 配置
│   │   │   └── analyze_task.py  ← 异步任务
│   │   ├── models/
│   │   │   ├── database.py      ← SQLAlchemy 模型
│   │   │   └── schemas.py        ← Pydantic 模型
│   │   └── core/
│   │       ├── config.py        ← 配置
│   │       └── database.py      ← 数据库连接
│   ├── uploads/                 ← 上传文件临时存储
│   │   └── {task_id}/
│   │       └── logcat.txt
│   └── data/
│       └── app.db               ← SQLite 数据库
│
├── src/                        ← CLI 模块 (被后端复用)
│   ├── config_manager.py       ← 配置加载
│   ├── input_parser.py         ← Bug 信息解析
│   ├── log_filter.py           ← 日志过滤
│   ├── template_manager.py     ← 模板管理
│   ├── ai_client.py            ← AI API 调用
│   ├── rag_knowledge_base.py   ← RAG 检索
│   └── result_generator.py     ← 报告生成
│
├── config/
│   └── config.yaml             ← AI 配置
│
├── results/                    ← 分析结果存储
│   └── {bug_id}_analysis_{ts}.md
│
└── filtered/                   ← 过滤后的日志
    └── {task_id}_filtered.md
```

---

## 7. 启动方式

### Docker 部署 (推荐)

```bash
# Windows
start.bat

# 或手动
docker-compose up -d --build

# 访问
# 前端: http://localhost
# 后端 API: http://localhost:8000/docs
```

### 手动启动

```bash
# 1. 启动 Redis
redis-server

# 2. 启动后端
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. 启动 Celery Worker
cd backend
celery -A app.tasks.celery_app worker --loglevel=info

# 4. 启动前端
cd frontend
npm run dev
```

---

## 8. 关键技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | Vue 3 + Element Plus |
| 构建工具 | Vite |
| 后端框架 | FastAPI |
| 数据库 | SQLite + SQLAlchemy |
| 任务队列 | Celery |
| 消息中间件 | Redis |
| 向量数据库 | ChromaDB (RAG) |
| AI 提供商 | OpenAI / DeepSeek / Claude |

---

## 9. 核心服务详解

### AnalyzerService - 桥接 Web 后端与 CLI 模块

位置：[backend/app/services/analyzer_service.py](backend/app/services/analyzer_service.py)

这是 Web 应用的核心，它复用了 `src/` 目录下所有 CLI 模块：

```python
class AnalyzerService:
    def analyze_async(self, bug_id, description, keywords, ...,
                      progress_callback=None):
        # 5%: 解析 Bug 信息
        bug_info = BugInfo(...)

        # 10%: 过滤日志
        log_filter = LogFilter(keywords, time_range)
        filtered_log = log_filter.filter_log_file(...)

        # 40%: RAG 检索 (可选)
        if use_rag:
            rag_knowledge = self.rag.retrieve(...)

        # 55%: 加载模板
        template = template_manager.load_template(template_name)

        # 60%: 构建 Prompt
        prompt = ai_client.build_prompt(...)

        # 70%: 调用 AI
        ai_response = ai_client.analyze(prompt)

        # 95%: 生成报告
        result = result_generator.generate_result(...)

        return result
```
