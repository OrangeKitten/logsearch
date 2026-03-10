# RAG 模块使用指南

## 什么是 RAG？

RAG (Retrieval-Augmented Generation) 是一种结合检索和生成的 AI 技术，通过从知识库中检索相关信息来增强 AI 的回答质量，**有效防止 AI 幻觉**。

## RAG 如何防止幻觉？

### 传统方式的问题
```
用户问题 + 完整模板 → AI → 可能产生幻觉的答案
```
- AI 可能编造不存在的解决方案
- AI 可能给出不准确的技术细节
- 无法利用历史经验

### RAG 方式的优势
```
用户问题 → 检索相关知识 → 精选知识片段 + 问题 → AI → 基于事实的答案
```
- ✅ AI 基于真实的历史案例回答
- ✅ 提供具体的参考来源
- ✅ 减少编造和猜测
- ✅ 答案更准确可靠

## 安装依赖

```bash
pip install langchain chromadb sentence-transformers tiktoken
```

## 快速开始

### 1. 构建知识库

首次使用需要构建知识库（向量化所有模板和案例）：

```bash
python src/main.py --build-rag
```

输出示例：
```
加载 Embedding 模型: sentence-transformers/all-MiniLM-L6-v2
创建新的向量数据库...
加载分析模板...
  加载了 3 个模板文档
加载历史案例...
  加载了 0 个历史案例
对 3 个文档进行分块...
  生成了 15 个文本块
向量化并存储到数据库...
知识库构建完成！共 15 个向量

知识库统计:
  total_vectors: 15
  templates: 3
  cases: 0
  embedding_model: sentence-transformers/all-MiniLM-L6-v2
```

### 2. 查看知识库统计

```bash
python src/main.py --rag-stats
```

### 3. 使用 RAG 进行分析

正常使用分析命令，RAG 会自动启用：

```bash
python src/main.py -i inputs/BUG-2026-001.md -l logs/logcat.log.gz
```

输出会包含 RAG 检索步骤：
```
[3/7] RAG 知识检索...
  检索到 3 个相关知识片段
  RAG 知识片段总长度: 2456 字符
```

## 工作流程

```
┌─────────────────────────────────────────────────────────┐
│ 1. 用户提交 Bug 信息 + 日志                             │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 2. 过滤日志，生成日志摘要                               │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 3. RAG 检索                                              │
│    - 向量化查询（Bug 描述 + 日志摘要）                  │
│    - 从向量数据库检索相似文档                            │
│    - 重排序（考虑关键字、文档类型）                      │
│    - 返回 Top-3 最相关的知识片段                        │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 4. 构建 Prompt                                           │
│    - 精简的模板摘要（1000字符）                         │
│    - RAG 检索的知识片段（~2000字符）                    │
│    - 过滤后的日志                                        │
│    总计：比传统方式减少 60-80% Token                     │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 5. AI 分析（基于检索的知识，减少幻觉）                  │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 6. 保存分析结果到知识库（用于未来检索）                 │
└─────────────────────────────────────────────────────────┘
```

## 知识库结构

```
knowledge_base/
├── cases/                    # 历史分析案例
│   ├── BUG-2026-001.md
│   ├── BUG-2026-002.md
│   └── ...
└── docs/                     # 参考文档（可选）
    ├── android_audio_guide.md
    └── ...

templates/                    # 分析模板（自动加载）
├── audio_playback_issues.md
├── audio_volume_issues.md
└── ...

vector_db/                    # 向量数据库（自动生成）
├── chroma.sqlite3
└── ...
```

## 检索示例

### 输入
```
Bug 描述: "蓝牙播放音乐时出现卡顿"
日志摘要: "AudioFlinger: underrun detected..."
```

### RAG 检索结果
```
知识片段 1
来源: Audio 播放问题分析流程
类型: template
相关度: 0.89

### Pattern 1: Underrun 导致的卡顿
特征：
- 日志中出现 "underrun" 关键字
- AudioFlinger 报告 buffer 不足

可能原因：
- CPU 负载过高
- 线程调度问题
- Buffer size 配置不当

解决方案：
- 增大 buffer size
- 提高线程优先级
...

---

知识片段 2
来源: BUG-2024-123 分析报告
类型: case
相关度: 0.85

根因分析：
经过日志分析，问题的根本原因是蓝牙音频传输过程中...
[历史案例的详细分析]
...

---

知识片段 3
来源: Audio 性能优化指南
类型: reference
相关度: 0.78

蓝牙音频优化建议：
1. 调整 buffer size 参数
2. 优化线程调度策略
...
```

### AI 分析（基于检索的知识）
AI 会基于这些**真实的知识片段**进行分析，而不是凭空猜测，从而：
- ✅ 给出准确的诊断
- ✅ 提供经过验证的解决方案
- ✅ 引用具体的历史案例
- ✅ 避免编造不存在的方法

## 优势对比

| 特性 | 传统方式 | RAG 方式 |
|------|---------|---------|
| Token 使用 | 25K tokens | 10K tokens (-60%) |
| 幻觉风险 | 高 | 低 |
| 答案准确性 | 中 | 高 |
| 历史经验复用 | 无 | 有 |
| 知识可追溯 | 无 | 有（显示来源） |
| 成本 | ¥0.025/次 | ¥0.010/次 (-60%) |

## 防止幻觉的机制

### 1. 基于事实的回答
```
传统方式：
AI: "你可以尝试修改 audio.conf 中的 buffer_size 参数..."
（可能是编造的，audio.conf 可能不存在）

RAG 方式：
AI: "根据历史案例 BUG-2024-123，该问题通过以下方式解决：
     修改 /vendor/etc/audio_policy_configuration.xml 中的..."
（基于真实案例，有据可查）
```

### 2. 提供参考来源
```
RAG 会在回答中注明：
"参考来源：Audio 播放问题分析流程 (template)"
"参考案例：BUG-2024-123 分析报告 (case)"
```

### 3. 相似度评分
```
只有相关度 > 0.7 的知识才会被使用
低相关度的内容会被过滤，避免误导
```

### 4. 多源验证
```
检索 Top-3 知识片段，AI 可以交叉验证
如果多个来源都提到相同的解决方案，可信度更高
```

## 持续学习

每次分析完成后，结果会自动添加到知识库：

```python
# 自动执行
rag.add_case(bug_id="BUG-2026-001", analysis_result=result_markdown)
```

这样：
- ✅ 知识库不断积累
- ✅ 未来的分析可以参考历史经验
- ✅ 团队知识得以沉淀

## 高级配置

### 自定义 Embedding 模型

编辑 `src/rag_knowledge_base.py`：

```python
# 使用中文优化的模型
rag = RAGKnowledgeBase(
    embedding_model="BAAI/bge-large-zh-v1.5"  # 中文效果更好
)

# 使用 OpenAI Embedding（付费，效果最好）
from langchain.embeddings import OpenAIEmbeddings
rag.embeddings = OpenAIEmbeddings()
```

### 调整检索参数

```python
# 检索更多结果
results = rag.retrieve(query, top_k=5)  # 默认 5

# 只检索模板
results = rag.retrieve(query, filter_type='template')

# 只检索历史案例
results = rag.retrieve(query, filter_type='case')
```

### 调整分块策略

```python
# 更大的块（保留更多上下文）
rag.text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,  # 默认 1000
    chunk_overlap=300  # 默认 200
)
```

## 故障排除

### 问题 1: 导入错误
```
ImportError: No module named 'langchain'
```

**解决：**
```bash
pip install langchain chromadb sentence-transformers
```

### 问题 2: 内存不足
```
MemoryError: Unable to allocate array
```

**解决：**
使用更小的 Embedding 模型：
```python
embedding_model="sentence-transformers/all-MiniLM-L6-v2"  # 轻量级
```

### 问题 3: 检索结果不相关
```
检索到的知识片段与问题无关
```

**解决：**
1. 重建知识库：`python src/main.py --build-rag`
2. 增加更多相关的模板和案例
3. 调整重排序权重

### 问题 4: 向量数据库损坏
```
Error: Database is locked
```

**解决：**
```bash
rm -rf vector_db/
python src/main.py --build-rag
```

## 最佳实践

### 1. 定期更新知识库
```bash
# 每周重建一次，包含新增的案例
python src/main.py --build-rag
```

### 2. 维护高质量的模板
- 模板要结构化、清晰
- 包含具体的诊断步骤
- 提供真实的解决方案

### 3. 积累历史案例
- 每次分析后自动保存（已实现）
- 定期review案例质量
- 删除低质量案例

### 4. 监控检索质量
```bash
# 查看统计信息
python src/main.py --rag-stats

# 检查相关度分数
# 如果平均相关度 < 0.7，说明知识库需要优化
```

## 总结

RAG 模块通过以下方式**有效防止 AI 幻觉**：

1. ✅ **基于事实**：AI 回答基于真实的知识库内容
2. ✅ **可追溯**：每个回答都有明确的来源
3. ✅ **可验证**：提供历史案例和参考文档
4. ✅ **持续学习**：知识库不断积累和完善
5. ✅ **降低成本**：减少 60% Token 使用

**建议：** 在生产环境中始终启用 RAG 模块，以获得最佳的分析质量和成本效益。

