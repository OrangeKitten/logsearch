"""
分析服务 - 封装 LogAnalyzer 业务逻辑
"""
import sys
from pathlib import Path
from typing import List, Dict, Callable, Optional
from datetime import datetime
import json

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.config_manager import Config
from src.input_parser import BugInfo
from src.log_filter import LogFilter
from src.template_manager import TemplateManager
from src.ai_client import AIClient
from src.result_generator import ResultGenerator

# RAG 模块（可选）
try:
    from src.rag_knowledge_base import RAGKnowledgeBase
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False


class AnalyzerService:
    """分析服务（封装 LogAnalyzer）"""

    def __init__(self, config_path: str = None):
        """
        初始化分析服务

        Args:
            config_path: 配置文件路径
        """
        # 加载配置
        self.config = Config(config_path)

        # 初始化各个模块
        self.template_manager = TemplateManager(str(self.config.get_path('templates')))
        self.result_generator = ResultGenerator(str(self.config.get_path('results')))

        # RAG 知识库（可选）
        self.rag = None
        if RAG_AVAILABLE:
            try:
                rag_config = self.config.rag_config
                self.rag = RAGKnowledgeBase(
                    knowledge_base_dir=rag_config.get('knowledge_base_dir', './knowledge_base'),
                    templates_dir=str(self.config.get_path('templates')),
                    persist_dir=rag_config.get('vector_db_dir', './vector_db'),
                    embedding_model=rag_config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2'),
                    debug=False
                )
            except Exception as e:
                print(f"RAG 初始化失败: {e}")
                self.rag = None

        # AI 客户端（延迟初始化）
        self.ai_client = None

    def analyze_async(
        self,
        bug_id: str,
        description: str,
        keywords: List[str],
        timestamp: Optional[datetime],
        time_range_start: Optional[datetime],
        time_range_end: Optional[datetime],
        log_files: List[str],
        template: Optional[str] = None,
        use_rag: bool = False,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> Dict:
        """
        执行异步分析（支持进度回调）

        Args:
            bug_id: Bug ID
            description: 问题描述
            keywords: 关键字列表
            timestamp: Bug 发生时间
            time_range_start: 时间范围开始
            time_range_end: 时间范围结束
            log_files: 日志文件路径列表
            template: 模板名称（可选）
            use_rag: 是否使用 RAG
            progress_callback: 进度回调函数 callback(progress: int, step: str)

        Returns:
            分析结果字典
        """

        def update_progress(progress: int, step: str):
            """更新进度"""
            if progress_callback:
                progress_callback(progress, step)

        # 步骤 1: 构建 BugInfo
        update_progress(5, "解析 Bug 信息...")
        bug_info = BugInfo(
            bug_id=bug_id,
            description=description,
            keywords=keywords,
            timestamp=timestamp,
            time_range={
                'start': time_range_start,
                'end': time_range_end
            } if time_range_start or time_range_end else None,
            log_files=log_files
        )

        # 步骤 2: 过滤日志
        update_progress(10, "过滤日志文件...")

        # 合并默认关键字和用户关键字
        all_keywords = list(set(
            self.config.get('log.default_keywords', []) + keywords
        ))

        log_filter = LogFilter(
            keywords=all_keywords,
            time_range=bug_info.time_range
        )

        # 生成过滤后的日志文件路径
        filtered_dir = self.config.get_path('filtered')
        filtered_path = filtered_dir / f"{bug_id}_filtered.md"

        # 根据文件数量选择过滤方法
        if len(log_files) == 1:
            filtered_log = log_filter.filter_log_file(log_files[0], str(filtered_path))
        else:
            filtered_log = log_filter.filter_log_files(log_files, str(filtered_path))

        stats = log_filter.get_statistics()
        update_progress(30, f"日志过滤完成（{stats['line_count']} 行）...")

        # 步骤 3: RAG 知识检索（如果启用）
        rag_knowledge = ""
        use_rag_mode = use_rag and self.rag and self.config.rag_config.get('auto_select_template', False) == False

        if use_rag and self.rag:
            update_progress(40, "RAG 知识检索...")
            try:
                log_summary = filtered_log[:500] if len(filtered_log) > 500 else filtered_log
                rag_config = self.config.rag_config
                top_k = rag_config.get('top_k', 3)

                results = self.rag.retrieve_with_rerank(
                    query=log_summary,
                    bug_description=description,
                    top_k=top_k
                )

                if results:
                    rag_knowledge = "\n\n## 相关知识（RAG 检索）\n\n"
                    for i, result in enumerate(results, 1):
                        metadata = result['metadata']
                        rag_knowledge += f"### 知识片段 {i}\n"
                        rag_knowledge += f"**来源**: {metadata.get('title', metadata.get('file_name'))}\n"
                        rag_knowledge += f"**类型**: {metadata.get('type')}\n"
                        rag_knowledge += f"**相关度**: {result.get('rerank_score', result['similarity_score']):.2f}\n\n"
                        rag_knowledge += f"{result['content'][:800]}...\n\n"
                        rag_knowledge += "---\n\n"

                update_progress(50, "RAG 检索完成...")
            except Exception as e:
                print(f"RAG 检索失败: {e}")
                rag_knowledge = ""
                use_rag_mode = False
        else:
            update_progress(50, "跳过 RAG 检索...")

        # 步骤 4: 选择分析模板
        template_content = ""
        if use_rag_mode:
            update_progress(55, "使用 RAG 模式...")
        else:
            update_progress(55, "选择分析模板...")
            if template is None:
                template = self.template_manager.auto_select_template(
                    keywords,
                    description
                )

            template_content = self.template_manager.load_template(template)

        # 步骤 5: 构建 AI 提示词
        update_progress(60, "构建 AI 提示词...")

        # 初始化 AI 客户端
        if self.ai_client is None:
            self.ai_client = AIClient(self.config.ai_config)

        # 格式化时间信息
        timestamp_str = timestamp.strftime('%Y-%m-%d %H:%M:%S') if timestamp else "未指定"

        # 根据模式构建 Prompt
        if use_rag_mode:
            prompt_template = rag_knowledge
        elif rag_knowledge:
            prompt_template = template_content + "\n\n" + rag_knowledge
        else:
            prompt_template = template_content

        prompt = self.ai_client.build_prompt(
            bug_description=description,
            timestamp=timestamp_str,
            analysis_template=prompt_template,
            filtered_log=filtered_log
        )

        # 步骤 6: 调用 AI 分析
        update_progress(70, "调用 AI 进行分析...")

        try:
            ai_response = self.ai_client.analyze(prompt)
            update_progress(90, "AI 分析完成...")
        except Exception as e:
            raise Exception(f"AI 调用失败: {e}")

        # 步骤 7: 生成结果
        update_progress(95, "生成分析报告...")

        result_markdown = self.result_generator.generate_result(
            bug_id=bug_id,
            bug_description=description,
            ai_response=ai_response,
            model_name=self.config.get('ai.model')
        )

        # 将分析结果添加到 RAG 知识库
        if self.rag:
            try:
                self.rag.add_case(bug_id, result_markdown)
            except Exception as e:
                print(f"添加到知识库失败: {e}")

        update_progress(100, "分析完成！")

        # 获取结果文件路径（从 result_generator 获取最新生成的文件）
        results_dir = self.config.get_path('results')
        result_files = sorted(results_dir.glob(f"{bug_id}_analysis_*.md"), reverse=True)
        result_path = str(result_files[0]) if result_files else None

        return {
            'filtered_log_path': str(filtered_path),
            'result_path': result_path,
            'result_content': result_markdown,
            'statistics': stats
        }

    def get_templates(self) -> List[Dict]:
        """
        获取所有可用模板

        Returns:
            模板信息列表
        """
        templates = []
        for template_name in self.template_manager.list_templates():
            info = self.template_manager.get_template_info(template_name)
            templates.append({
                'name': template_name,
                'title': info['title'],
                'description': info.get('description', ''),
                'categories': info.get('categories', [])
            })
        return templates
