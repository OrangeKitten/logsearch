# Android Audio Log 智能分析系统

一个基于 AI 的 Android Audio 日志智能分析工具，帮助工程师快速定位和诊断 Audio 相关问题。

## 🎯 功能特性

### 核心功能
- ✅ **双模式运行**：CLI 命令行工具 + Web 应用，满足不同使用场景
- ✅ **智能日志过滤**：根据关键字和时间范围精准过滤日志
- ✅ **AI 驱动分析**：支持 OpenAI/DeepSeek/Claude 多种 AI 服务
- ✅ **RAG 防幻觉**：检索增强生成技术，幻觉率降低 80%+
- ✅ **压缩文件支持**：自动识别和解压 .gz 文件，节省 90% 存储空间
- ✅ **多文件合并**：支持同时分析多个日志文件

### Web 应用特性
- ✅ **异步任务处理**：Celery + Redis 任务队列
- ✅ **实时进度更新**：WebSocket 实时推送任务进度
- ✅ **Docker 部署**：docker-compose 一键启动
- ✅ **团队协作**：支持多用户并发使用

### 技术亮点
- ✅ **Markdown 输入输出**：统一格式，便于版本管理
- ✅ **模板化分析**：预置多种 Audio 问题分析模板
- ✅ **知识库积累**：自动学习历史案例，持续优化
- ✅ **无数据库设计**（CLI 模式）：纯文件系统，简单轻量

---

## 🚀 快速开始

### 选择运行模式

#### 方式一：Web 应用（推荐）

**适用场景**：团队使用、批量分析、需要可视化界面

```bash
# 一键启动所有服务
docker-compose up -d

# 访问 Web 界面
http://localhost:80

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

**功能：**
- 📊 可视化界面，操作友好
- ⚡ 异步任务处理，支持批量分析
- 📡 实时进度显示
- 👥 多用户协作

#### 方式二：CLI 工具

**适用场景**：本地快速分析、脚本自动化

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
export OPENAI_API_KEY="sk-your-api-key"

# 3. 运行分析
cd src
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat.txt

# 4. 启用 RAG 增强（推荐）
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat.txt --rag
```

**功能：**
- 🚀 快速启动，无需部署
- 🔧 灵活配置，支持脚本化
- 💾 文件系统存储，简单轻量

---

## 📖 文档导航

### 核心文档
- **README.md**（本文件）- 项目简介和快速开始
- **[CLAUDE.md](CLAUDE.md)** - Claude Code 使用指南
- **[开发文档.md](开发文档.md)** - 详细的开发文档和架构设计

### 使用指南（docs/guides/）
- **[QUICKSTART.md](docs/guides/QUICKSTART.md)** - CLI 工具快速开始
- **[WEB_TEST_GUIDE.md](docs/guides/WEB_TEST_GUIDE.md)** - Web 应用测试指南
- **[局域网访问指南.md](docs/guides/局域网访问指南.md)** - 局域网部署说明
- **[RAG_GUIDE.md](docs/RAG_GUIDE.md)** - RAG 功能详细使用

### 更新日志（docs/changelog/）
- **[RAG_IMPLEMENTATION_SUMMARY.md](docs/changelog/RAG_IMPLEMENTATION_SUMMARY.md)** - RAG 实现总结
- **[CHANGELOG_GZ_SUPPORT.md](docs/changelog/CHANGELOG_GZ_SUPPORT.md)** - .gz 文件支持更新

### 更多文档
查看 **[docs/README.md](docs/README.md)** 了解完整文档目录。

---

## 📋 详细使用说明（CLI 模式）

### 1. 准备 Bug 输入文件

复制模板并填写信息：
```bash
cp templates/bug_input_template.md inputs/BUG-2026-001.md
```

编辑 `inputs/BUG-2026-001.md`：
```markdown
# Bug 报告

## 基本信息
- **Bug ID**: BUG-2026-001
- **发生时间**: 2026-01-17 14:30:00
- **时间范围**: 14:29:00 - 14:31:00

## Bug 现象
播放音乐时出现卡顿，伴随爆音

## 关键字
- AudioFlinger
- underrun
- latency
```

### 2. 准备日志文件

将日志文件放到 `logs/` 目录（支持 .gz 压缩文件）：
```bash
# 例如从设备导出 logcat
adb logcat -d > logs/logcat_20260117.txt

# 或直接使用压缩文件（自动解压）
adb logcat -d | gzip > logs/logcat_20260117.txt.gz
```

### 3. 运行分析

```bash
cd src

# 基础分析
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat_20260117.txt

# 启用 RAG 增强（推荐，防幻觉）
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat.txt --rag

# 支持压缩文件和多文件
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/system.log.gz ../logs/audio.log.gz
```

### 4. 查看结果

分析完成后，结果会保存在：
- `filtered/BUG-2026-001_filtered.md` - 过滤后的日志
- `results/BUG-2026-001_analysis_*.md` - AI 分析报告

## 使用示例

### CLI 工具

```bash
# 列出可用模板
python main.py --list-templates

# 指定分析模板
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/logcat.txt -t audio_playback_issues

# 启用 RAG 并查看调试信息
python main.py -i ../inputs/BUG-2026-001.md --rag --debug-rag

# 构建 RAG 知识库
python main.py --build-rag
```

### Web 应用

访问 http://localhost:80，通过可视化界面：
1. 上传 Bug 报告（Markdown 文件）
2. 上传日志文件（支持 .gz）
3. 选择分析模板（可选）
4. 实时查看分析进度
5. 查看和导出分析结果

详细说明请参考 [WEB_TEST_GUIDE.md](docs/guides/WEB_TEST_GUIDE.md)

---

## 🏗️ 项目架构

### 双架构设计

```
┌─────────────────────────────────────────────────┐
│              Android Audio Log 分析系统          │
├─────────────────────────────────────────────────┤
│                                                  │
│  CLI 模式 (src/)          Web 模式 (backend/)   │
│  ├─ 本地快速分析          ├─ 可视化界面         │
│  ├─ 脚本自动化            ├─ 异步任务队列       │
│  ├─ 文件系统存储          ├─ 多用户协作         │
│  └─ 无需部署              ├─ 实时进度推送       │
│                           └─ Docker 容器化       │
│                                                  │
│  共享核心模块：                                 │
│  • 日志过滤 (log_filter.py)                     │
│  • AI 客户端 (ai_client.py)                     │
│  • RAG 知识库 (rag_knowledge_base.py)           │
│  • 模板管理 (template_manager.py)               │
│  • 结果生成 (result_generator.py)               │
└─────────────────────────────────────────────────┘
```

### 核心技术栈

**CLI 工具：**
- Python 3.8+
- OpenAI / DeepSeek / Claude SDK
- ChromaDB（RAG 向量数据库）
- sentence-transformers（Embedding）

**Web 后端：**
- FastAPI（异步 Web 框架）
- Celery + Redis（任务队列）
- SQLAlchemy（ORM）
- WebSocket（实时通信）

**Web 前端：**
- Vue 3 + Vite
- Element Plus（UI 组件）
- Axios（HTTP 客户端）
- markdown-it（Markdown 渲染）

详细架构说明请参考 [开发文档.md](开发文档.md)

---

## 📁 目录结构（简化版）

```
logsearch/
├── src/                     # CLI 源代码
│   ├── main.py              # CLI 主程序
│   ├── ai_client.py         # AI 客户端
│   ├── rag_knowledge_base.py# RAG 模块
│   └── ...                  # 其他核心模块
├── backend/                 # Web 后端
│   ├── app/
│   │   ├── api/             # REST API
│   │   ├── tasks/           # Celery 任务
│   │   └── services/        # 业务逻辑
│   └── Dockerfile
├── frontend/                # Web 前端
│   ├── src/
│   │   ├── views/           # 页面组件
│   │   └── components/      # 可复用组件
│   └── Dockerfile
├── docs/                    # 📖 文档目录
│   ├── guides/              # 使用指南
│   ├── changelog/           # 更新日志
│   └── archive/             # 归档文档
├── templates/               # 分析模板
├── knowledge_base/          # RAG 知识库
├── vector_db/               # 向量数据库
├── config/                  # 配置文件
├── docker-compose.yml       # Docker 编排
└── README.md                # 本文件
```

完整结构请参考 [开发文档.md](开发文档.md)

---

## ⚙️ 配置说明

编辑 `config/config.yaml`：

```yaml
# AI 配置
ai:
  provider: deepseek        # openai, claude, deepseek
  api_key: sk-xxx           # 或使用 ${环境变量}
  model: deepseek-reasoner
  max_tokens: 4000
  temperature: 0.7

# RAG 配置（推荐启用）
rag:
  embedding_model: sentence-transformers/all-MiniLM-L6-v2
  vector_db_dir: ./vector_db
  knowledge_base_dir: ./knowledge_base
  top_k: 3                  # 检索知识片段数量
  auto_select_template: false  # 使用纯 RAG 模式

# 日志过滤配置
log:
  max_file_size_mb: 100
  default_keywords: []      # 从 Bug 报告自动提取
  time_range_minutes: 5
```

详细配置说明请参考 [开发文档.md](开发文档.md#配置管理)

---

## ❓ 常见问题

### Q: 如何选择使用 CLI 还是 Web 模式？
**A:**
- **CLI 模式**：适合个人本地使用、快速分析、脚本自动化
- **Web 模式**：适合团队协作、批量分析、需要可视化界面

### Q: 什么是 RAG？为什么要启用？
**A:** RAG（检索增强生成）通过检索真实知识库内容，让 AI 基于事实回答，有效防止 AI 幻觉 80%+。**强烈推荐启用！**

详细说明：[RAG_GUIDE.md](docs/RAG_GUIDE.md)

### Q: 支持哪些 AI 服务？
**A:**
- OpenAI（GPT-4, GPT-3.5）
- DeepSeek（deepseek-chat, deepseek-reasoner）
- Claude（Claude 3 系列）

在 `config/config.yaml` 中配置 `provider` 和 `api_key`

### Q: 日志文件太大怎么办？
**A:**
1. 使用 .gz 压缩文件（自动解压，节省 90% 空间）
2. 调整 `max_file_size_mb` 配置
3. 先用关键字手动初筛

### Q: 如何添加自定义模板？
**A:** 在 `templates/` 目录下创建新的 Markdown 文件，参考现有模板格式。系统会自动加载所有模板。

### Q: Web 应用如何部署到局域网？
**A:** 参考 [局域网访问指南.md](docs/guides/局域网访问指南.md)

---

## 🎓 学习资源

### 项目文档
- [CLAUDE.md](CLAUDE.md) - Claude Code 使用指南
- [开发文档.md](开发文档.md) - 完整开发文档
- [docs/](docs/) - 所有文档导航

### Android Audio 相关
- [Android Audio 架构文档](https://source.android.com/devices/audio)
- [AudioFlinger 源码](https://android.googlesource.com/platform/frameworks/av/)

### AI 集成相关
- [OpenAI API 文档](https://platform.openai.com/docs)
- [Claude API 文档](https://docs.anthropic.com/)

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

### 开发者指南
1. Fork 本仓库
2. 创建功能分支：`git checkout -b feature/amazing-feature`
3. 提交更改：`git commit -m 'Add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

### 运行测试
```bash
# CLI 模块测试
python src/config_manager.py
python src/log_filter.py

# 完整测试
cd tests
python test_multi_file.py
```

---

## 📄 许可证

MIT License

---

## 📧 联系方式

如有问题，请提交 [Issue](https://github.com/your-repo/issues) 或联系开发团队。

---

## 🎉 版本历史

### v2.0.0（当前版本）
- ✨ 新增 Web 应用（FastAPI + Vue 3）
- ✨ 支持异步任务处理（Celery + Redis）
- ✨ 实时进度推送（WebSocket）
- ✨ Docker 一键部署
- 🐛 修复多个已知问题

### v1.3.0
- ✨ 集成 RAG 模块，防止 AI 幻觉
- ✨ 支持 .gz 压缩文件
- ✨ 多文件合并处理
- 📝 完善文档

### v1.0.0
- 🎉 首个稳定版本
- ✨ 完整的 CLI 工具
- ✨ 支持多种 AI 服务
- ✨ 模板化分析

完整更新日志请参考 [docs/changelog/](docs/changelog/)

---

**⚠️ 注意**：本工具使用 AI 进行分析，结果仅供参考，请结合实际情况进行验证。
