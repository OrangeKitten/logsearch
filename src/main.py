"""
Android Audio Log 智能分析系统 - 主程序
"""

import sys
import argparse
from pathlib import Path
from typing import List

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from config_manager import Config
from input_parser import InputParser, BugInfo
from log_filter import LogFilter
from template_manager import TemplateManager
from ai_client import AIClient
from result_generator import ResultGenerator

# RAG 模块（可选）
try:
    print("正在加载 RAG 模块（首次加载较慢，请稍候...）")
    from rag_knowledge_base import RAGKnowledgeBase
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    print("提示: RAG 模块未安装，将使用传统模板方式")


class LogAnalyzer:
    """日志分析器主类"""
    
    def __init__(self, config_path: str = None, debug_rag: bool = False, debug_prompt: bool = False):
        """
        初始化日志分析器
        
        Args:
            config_path: 配置文件路径
            debug_rag: 是否启用 RAG 调试模式（打印召回和重排结果）
            debug_prompt: 是否启用 Prompt 调试模式（打印完整 Prompt）
        """
        # 加载配置
        self.config = Config(config_path)
        self.debug_rag = debug_rag
        self.debug_prompt = debug_prompt
        
        # 初始化各个模块
        self.input_parser = InputParser()
        self.template_manager = TemplateManager(str(self.config.get_path('templates')))
        self.result_generator = ResultGenerator(str(self.config.get_path('results')))
        
        # RAG 知识库（可选）
        self.rag = None
        if RAG_AVAILABLE:
            try:
                print("初始化 RAG 知识库...")
                rag_config = self.config.rag_config
                self.rag = RAGKnowledgeBase(
                    knowledge_base_dir=rag_config.get('knowledge_base_dir', './knowledge_base'),
                    templates_dir=str(self.config.get_path('templates')),
                    persist_dir=rag_config.get('vector_db_dir', './vector_db'),
                    embedding_model=rag_config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2'),
                    debug=debug_rag  # 传递调试标志
                )
                print("RAG 知识库初始化完成")
            except Exception as e:
                print(f"RAG 初始化失败: {e}")
                self.rag = None
        
        # AI 客户端（延迟初始化，因为可能需要用户输入 API Key）
        self.ai_client = None
    
    def analyze(self, input_file: str, log_file: str = None, log_files: List[str] = None, template_name: str = None, use_rag: bool = False):
        """
        执行完整的分析流程
        
        Args:
            input_file: Bug 输入 Markdown 文件路径
            log_file: 原始日志文件路径（单文件）
            log_files: 原始日志文件路径列表（多文件）
            template_name: 分析模板名称（可选，自动选择）
            use_rag: 是否使用 RAG 知识检索
        """
        print("=" * 60)
        print("Android Audio Log 智能分析系统")
        print("=" * 60)
        
        # 步骤 1: 解析用户输入
        print("\n[1/6] 解析 Bug 输入文件...")
        bug_info = self.input_parser.parse_file(input_file)
        print(f"  Bug ID: {bug_info.bug_id}")
        print(f"  描述: {bug_info.description}")
        print(f"  关键字: {', '.join(bug_info.keywords)}")
        
        # 如果命令行没有提供日志文件，尝试从输入文件中读取
        if not log_file and not log_files:
            if bug_info.log_files:
                log_files = bug_info.log_files
                print(f"  从输入文件读取到 {len(log_files)} 个日志文件")
            else:
                raise ValueError("未指定日志文件：请在命令行使用 -l 参数，或在输入文件的 '## 日志文件' 章节中指定")
        
        # 统一处理为列表
        if log_file:
            log_files = [log_file]
        
        # 步骤 2: 过滤日志
        print("\n[2/6] 过滤日志文件...")
        print(f"  文件数量: {len(log_files)}")
        
        # 合并默认关键字和用户关键字
        keywords = list(set(
            self.config.get('log.default_keywords', []) + bug_info.keywords
        ))
        
        log_filter = LogFilter(
            keywords=keywords,
            time_range=bug_info.time_range
        )
        
        # 生成过滤后的日志文件路径
        filtered_dir = self.config.get_path('filtered')
        filtered_path = filtered_dir / f"{bug_info.bug_id}_filtered.md"
        
        # 根据文件数量选择过滤方法
        if len(log_files) == 1:
            filtered_log = log_filter.filter_log_file(log_files[0], str(filtered_path))
        else:
            filtered_log = log_filter.filter_log_files(log_files, str(filtered_path))
        
        stats = log_filter.get_statistics()
        
        print(f"  原始大小: {stats['original_size'] / 1024:.2f} KB")
        print(f"  过滤后大小: {stats['filtered_size'] / 1024:.2f} KB")
        print(f"  日志行数: {stats['line_count']}")
        print(f"  错误数量: {stats['error_count']}")
        if len(log_files) > 1:
            print(f"  处理文件数: {stats.get('file_count', len(log_files))}")
        print(f"  已保存到: {filtered_path}")
        
        # 步骤 3: RAG 知识检索（如果启用）
        rag_knowledge = ""
        use_rag_mode = use_rag and self.rag and self.config.rag_config.get('auto_select_template', False) == False
        
        if use_rag and self.rag:
            print("\n[3/7] RAG 知识检索...")
            try:
                # 生成日志摘要（取前500字符）
                log_summary = filtered_log[:500] if len(filtered_log) > 500 else filtered_log
                
                # 检索相关知识
                rag_config = self.config.rag_config
                top_k = rag_config.get('top_k', 3)
                
                results = self.rag.retrieve_with_rerank(
                    query=log_summary,
                    bug_description=bug_info.description,
                    top_k=top_k
                )
                
                print(f"  检索到 {len(results)} 个相关知识片段")
                
                # 格式化检索结果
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
                    
                    print(f"  RAG 知识片段总长度: {len(rag_knowledge)} 字符")
            except Exception as e:
                print(f"  RAG 检索失败: {e}")
                rag_knowledge = ""
                use_rag_mode = False
        else:
            print("\n[3/7] 跳过 RAG 检索（未启用）")
        
        # 步骤 4: 选择分析模板（RAG 模式下跳过）
        template_content = ""
        if use_rag_mode:
            print("\n[4/7] 跳过模板选择（使用 RAG 检索的知识片段）")
        else:
            print("\n[4/7] 选择分析模板...")
            if template_name is None:
                template_name = self.template_manager.auto_select_template(
                    bug_info.keywords, 
                    bug_info.description
                )
                print(f"  自动选择: {template_name}")
            else:
                print(f"  使用指定模板: {template_name}")
            
            template_content = self.template_manager.load_template(template_name)
        
        # 步骤 5: 构建 AI 提示词
        print("\n[5/7] 构建 AI 提示词...")
        
        # 初始化 AI 客户端
        if self.ai_client is None:
            self.ai_client = AIClient(self.config.ai_config)
        
        # 格式化时间信息
        if bug_info.timestamp:
            timestamp_str = bug_info.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        else:
            timestamp_str = "未指定"
        
        # 根据模式构建 Prompt
        if use_rag_mode:
            # RAG 模式：只使用检索的知识片段，不使用完整模板
            print(f"  使用 RAG 模式（纯检索知识，无预设模板）")
            prompt_template = rag_knowledge
        elif rag_knowledge:
            # 混合模式：模板 + RAG 知识
            print(f"  使用混合模式（模板 + RAG 知识）")
            prompt_template = template_content + "\n\n" + rag_knowledge
        else:
            # 传统模式：只使用模板
            print(f"  使用传统模式（仅模板）")
            prompt_template = template_content
        
        prompt = self.ai_client.build_prompt(
            bug_description=bug_info.description,
            timestamp=timestamp_str,
            analysis_template=prompt_template,
            filtered_log=filtered_log
        )
        
        token_count = self.ai_client.estimate_tokens(prompt)
        print(f"  提示词长度: {len(prompt)} 字符")
        print(f"  估算 Token 数: {token_count}")
        
        # 调试模式：打印完整 Prompt
        if self.debug_prompt:
            print("\n" + "="*80)
            print("[完整 Prompt 内容]")
            print("="*80)
            print(prompt)
            print("="*80 + "\n")
        
        # 步骤 6: 调用 AI 分析
        print("\n[6/7] 调用 AI 进行分析...")
        print(f"  使用模型: {self.config.get('ai.model')}")
        print(f"  请稍候...")
        
        try:
            ai_response = self.ai_client.analyze(prompt)
            print(f"  分析完成")
        except Exception as e:
            print(f"  AI 调用失败: {e}")
            return
        
        # 步骤 7: 生成结果并保存到 RAG
        print("\n[7/7] 生成分析报告...")
        
        result_markdown = self.result_generator.generate_result(
            bug_id=bug_info.bug_id,
            bug_description=bug_info.description,
            ai_response=ai_response,
            model_name=self.config.get('ai.model')
        )
        
        # 将分析结果添加到 RAG 知识库（用于未来检索）
        if self.rag:
            try:
                print("  添加分析结果到 RAG 知识库...")
                self.rag.add_case(bug_info.bug_id, result_markdown)
                print("  已添加到知识库")
            except Exception as e:
                print(f"  添加到知识库失败: {e}")
        
        print("\n" + "=" * 60)
        print("分析完成！")
        print("=" * 60)
        print(f"\n生成的文件:")
        print(f"  - 过滤日志: {filtered_path}")
        print(f"  - 分析报告: {self.result_generator.results_dir / f'{bug_info.bug_id}_analysis_*.md'}")
        
        # 显示结果预览
        print("\n" + "-" * 60)
        print("分析结果预览:")
        print("-" * 60)
        print(ai_response[:500] + "..." if len(ai_response) > 500 else ai_response)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Android Audio Log 智能分析系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 从输入文件读取日志路径
  python main.py -i inputs/BUG-2026-002-multi.md
  
  # 单个日志文件（命令行指定）
  python main.py -i inputs/BUG-2026-001.md -l logs/logcat.txt
  
  # 多个日志文件（命令行指定）
  python main.py -i inputs/BUG-2026-001.md -l logs/logcat1.txt logs/logcat2.txt logs/logcat3.txt
  
  # 支持 .gz 压缩文件
  python main.py -i inputs/BUG-2026-001.md -l logs/logcat.log.gz
  
  # 指定模板
  python main.py -i inputs/BUG-2026-001.md -t audio_playback_issues
  
  # 列出所有模板
  python main.py --list-templates
        """
    )
    
    parser.add_argument('-i', '--input', help='Bug 输入 Markdown 文件路径')
    parser.add_argument('-l', '--log', nargs='*', help='原始日志文件路径（支持多个文件，可选，如不提供则从输入文件读取）')
    parser.add_argument('-t', '--template', help='分析模板名称（可选，默认自动选择）')
    parser.add_argument('-c', '--config', help='配置文件路径（可选）')
    parser.add_argument('--rag', action='store_true', help='启用 RAG 知识检索（需要先构建知识库）')
    parser.add_argument('--list-templates', action='store_true', help='列出所有可用模板')
    parser.add_argument('--build-rag', action='store_true', help='构建/重建 RAG 知识库')
    parser.add_argument('--rag-stats', action='store_true', help='显示 RAG 知识库统计信息')
    parser.add_argument('--debug-rag', action='store_true', help='启用 RAG 调试模式（打印召回和重排结果）')
    parser.add_argument('--debug-prompt', action='store_true', help='启用 Prompt 调试模式（打印完整 Prompt）')
    
    args = parser.parse_args()
    
    # 创建分析器
    try:
        analyzer = LogAnalyzer(args.config, debug_rag=args.debug_rag, debug_prompt=args.debug_prompt)
    except Exception as e:
        print(f"错误: {e}")
        return 1
    
    # 列出模板
    if args.list_templates:
        print("可用的分析模板:")
        for template in analyzer.template_manager.list_templates():
            info = analyzer.template_manager.get_template_info(template)
            print(f"\n  {template}")
            print(f"    标题: {info['title']}")
            if info['categories']:
                print(f"    分类: {', '.join(info['categories'])}")
        return 0
    
    # 构建 RAG 知识库
    if args.build_rag:
        if not RAG_AVAILABLE:
            print("错误: RAG 模块未安装")
            print("安装命令: pip install langchain chromadb sentence-transformers")
            return 1
        
        if not analyzer.rag:
            print("初始化 RAG 知识库...")
            analyzer.rag = RAGKnowledgeBase(
                templates_dir=str(analyzer.config.get_path('templates')),
                persist_dir="./vector_db",
                debug=args.debug_rag  # 传递调试标志
            )
        
        print("\n构建 RAG 知识库...")
        analyzer.rag.build_knowledge_base(force_rebuild=True)
        
        print("\n知识库统计:")
        stats = analyzer.rag.get_statistics()
        for key, value in stats.items():
            print(f"  {key}: {value}")
        return 0
    
    # 显示 RAG 统计信息
    if args.rag_stats:
        if not RAG_AVAILABLE or not analyzer.rag:
            print("RAG 知识库未启用")
            return 1
        
        print("RAG 知识库统计信息:")
        stats = analyzer.rag.get_statistics()
        for key, value in stats.items():
            print(f"  {key}: {value}")
        return 0
    
    # 检查必需参数
    if not args.input:
        parser.print_help()
        return 1
    
    # 执行分析
    try:
        # 支持单个或多个日志文件
        if args.log:
            if len(args.log) == 1:
                analyzer.analyze(args.input, log_file=args.log[0], template_name=args.template, use_rag=args.rag)
            else:
                analyzer.analyze(args.input, log_files=args.log, template_name=args.template, use_rag=args.rag)
        else:
            # 从输入文件读取日志路径
            analyzer.analyze(args.input, template_name=args.template, use_rag=args.rag)
        return 0
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
