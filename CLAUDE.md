# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 在此代码库中工作时提供指导。

## 项目概述

**Android Audio 日志智能分析系统** - 一个基于 AI 的 Android Audio 日志分析工具，帮助工程师快速定位和诊断 Audio 相关问题。

系统从简单的 CLI 工具演进为全栈 Web 应用：
- **CLI 工具** (`src/` 目录)：原始的 Python 日志分析工具
- **Web 应用** (v2.0)：FastAPI 后端 + Vue 3 前端，支持异步任务处理

## 开发命令

### 启动应用

**Docker 部署（推荐）：**
```bash
# Linux/Mac
./start.sh

# Windows
start.bat

# 手动使用 Docker Compose
docker-compose up -d --build

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

**CLI 工具（传统方式）：**
```bash
cd src
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat.txt

# 列出可用模板
python main.py --list-templates

# 指定分析模板
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat.txt -t audio_playback_issues
```

### 后端开发

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 运行开发服务器
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 运行 Celery Worker
celery -A app.tasks.celery_app worker --loglevel=info --concurrency=2

# 访问 API 文档
# http://localhost:8000/docs
```

### 前端开发

```bash
cd frontend

# 安装依赖
npm install

# 运行开发服务器
npm run dev

# 构建生产版本
npm run build

# 预览生产构建
npm run preview
```

## 架构说明

### 双架构系统

本仓库包含两个独立但相关的系统：

**1. CLI 工具 (`src/` 目录)** - 原始 Python 模块：
- `config_manager.py` - YAML 配置管理和环境变量处理
- `input_parser.py` - 解析 Markdown Bug 报告，提取 Bug 信息、关键字、时间范围
- `log_filter.py` - 根据关键字和时间范围过滤 Android logcat 文件
- `template_manager.py` - 管理分析模板，支持自动模板选择
- `ai_client.py` - AI 集成（OpenAI/DeepSeek/Claude），负责构建 Prompt
- `rag_knowledge_base.py` - RAG 系统，使用 ChromaDB 和 sentence-transformers
- `result_generator.py` - 生成 Markdown/HTML 分析报告
- `main.py` - CLI 主流程编排

**2. Web 应用 (v2.0)**：
- **后端** (`backend/`)：FastAPI + SQLAlchemy + Celery + Redis
  - `app/api/routes/` - REST API 接口（任务、模板、WebSocket）
  - `app/core/` - 配置和数据库初始化
  - `app/models/` - SQLAlchemy 数据库模型
  - `app/services/` - 业务逻辑（复用 `src/` 中的 CLI 模块）
  - `app/tasks/` - Celery 异步任务（日志分析）
  - `app/utils/` - 共享工具函数

- **前端** (`frontend/`)：Vue 3 + Element Plus + Vite
  - Vue 单文件组件，用于文件上传、任务管理、结果展示
  - 通过 WebSocket 实时更新进度
  - Markdown 渲染分析结果

### 核心工作流程（CLI 和 Web 都使用此流程）

```
1. Bug 报告输入（Markdown） → input_parser.py 提取元数据
2. 日志过滤 → log_filter.py 根据关键字 + 时间范围过滤
3. 模板选择 → template_manager.py 自动选择或使用指定模板
4. RAG 增强（可选） → rag_knowledge_base.py 检索相关知识
5. Prompt 构建 → ai_client.py 组合 Bug 描述 + 过滤日志 + 模板 + RAG 上下文
6. AI 分析 → ai_client.py 调用 DeepSeek/OpenAI/Claude API
7. 结果生成 → result_generator.py 创建 Markdown/HTML 报告
```

### AI 集成流程

核心 AI 集成发生在 `src/ai_client.py` 中：
- `build_prompt()` 方法（第 127-157 行）组合：
  - Bug 描述（来自用户输入）
  - 时间戳信息
  - 分析模板内容
  - 过滤后的日志内容
  - RAG 检索的知识（如果启用）
- `analyze()` 方法发送 Prompt 到 AI API，带重试逻辑
- 支持多个提供商：OpenAI、DeepSeek、Claude

### RAG 系统

在 `config/config.yaml` 中启用后，RAG 系统（`src/rag_knowledge_base.py`）：
- 使用 `sentence-transformers` 做 Embedding（本地模型位于 `huggingface/`）
- 在 ChromaDB 中存储向量（`vector_db/` 目录）
- 从 `knowledge_base/` 目录检索 top-k 相关知识
- 将上下文注入 AI Prompt，提高分析准确性

### 数据库（仅 Web）

SQLite 数据库（`backend/data/app.db`）存储：
- 分析任务（状态、进度、结果）
- 任务历史和元数据
- 数据库模型位于 `backend/app/models/`

### 异步任务处理（仅 Web）

Celery Worker（`backend/app/tasks/`）异步处理日志分析：
- 使用 Redis 跟踪任务状态
- 通过 WebSocket 实时通知进度更新
- 支持批量任务队列管理

## 配置说明

### 主配置文件：`config/config.yaml`

```yaml
ai:
  provider: deepseek  # openai, claude, deepseek
  api_key: sk-xxx     # 可以使用 ${环境变量} 语法
  model: deepseek-reasoner
  max_tokens: 4000
  temperature: 0.7

log:
  max_file_size_mb: 100
  default_keywords: []  # 从 Bug 报告自动提取
  time_range_minutes: 5

rag:
  embedding_model: huggingface  # 本地模型路径
  vector_db_dir: ./vector_db
  knowledge_base_dir: ./knowledge_base
  top_k: 3
  auto_select_template: false
```

### Docker 环境配置：`.env`

从 `.env.example` 复制并配置：
- 数据库 URL
- Redis/Celery URL
- CORS 来源
- 调试模式

## 文件组织

### 输入/输出目录

- `inputs/` - 用户 Bug 报告（Markdown 格式，使用 `templates/bug_input_template.md` 模板）
- `logs/` - 原始 Android logcat 文件
- `filtered/` - 过滤后的日志文件（Markdown 格式，带统计信息）
- `results/` - AI 分析结果（Markdown/HTML）
- `templates/` - 分析模板（audio_playback_issues.md、audio_recording_issues.md 等）
- `knowledge_base/` - RAG 知识库文档
- `vector_db/` - ChromaDB 向量存储
- `backend/uploads/` - Web 上传的文件

### 模板结构

`templates/` 中的分析模板遵循以下模式：
- 问题分类
- 诊断步骤
- 常见问题模式
- 需要查找的关键日志模式
- 分析建议

系统可以根据 Bug 关键字和描述自动选择模板，也可以手动指定。

## 测试

CLI 模块支持直接执行进行测试：
```bash
python src/config_manager.py      # 测试配置加载
python src/input_parser.py        # 测试输入解析
python src/log_filter.py          # 测试日志过滤
python src/template_manager.py    # 测试模板管理
```

目前还没有正式的测试套件（参见 PROJECT_SUMMARY.md 中的未来计划）。

## 重要注意事项

- **基于文件的设计**：CLI 工具无需外部数据库（Web 版本使用 SQLite）
- **以 Markdown 为中心**：所有输入/输出使用 Markdown，便于阅读和版本控制
- **Android logcat 格式**：时间解析假定 Android logcat 格式（`MM-DD HH:MM:SS.mmm`）
- **AI API 成本**：系统会估算 token 使用量；处理大型日志时注意监控 API 成本
- **RAG 是可选的**：可以在配置中禁用，使用更简单的基于关键字的模板选择
- **双系统维护**：修改核心分析逻辑时，记得 CLI（`src/main.py`）和 Web 后端（`backend/app/tasks/`）可能都需要更新
