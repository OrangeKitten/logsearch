"""
RAG (Retrieval-Augmented Generation) 知识库模块
负责向量化知识、检索相关内容、减少 AI 幻觉
"""

import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import hashlib
import json
from datetime import datetime
import warnings




# ===== 必须在导入 HuggingFace 库之前设置环境变量 =====
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['HF_HUB_DISABLE_PROGRESS_BARS'] = '1'
# 设置离线模式，避免每次都尝试联网检查更新
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
warnings.filterwarnings('ignore')

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import Chroma
    from langchain_core.documents import Document
    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    LANGCHAIN_AVAILABLE = False
    print("警告: LangChain 未安装,RAG 功能将不可用")
    print("安装命令: pip install langchain langchain-community langchain-text-splitters chromadb sentence-transformers")
    print(f"详细错误: {e}")
    
    # 定义一个简单的 Document 类作为占位符
    class Document:
        def __init__(self, page_content: str, metadata: dict = None):
            self.page_content = page_content
            self.metadata = metadata or {}


class RAGKnowledgeBase:
    """RAG 知识库管理器"""
    def __init__(self, 
                 knowledge_base_dir: str = "./knowledge_base",
                 templates_dir: str = "./templates",
                 persist_dir: str = "./vector_db",
                 embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
                 debug: bool = False):
        """
        初始化 RAG 知识库
        
        Args:
            knowledge_base_dir: 知识库根目录
            templates_dir: 模板文件目录
            persist_dir: 向量数据库持久化目录
            embedding_model: Embedding 模型名称或本地路径
                - HuggingFace 模型名: "sentence-transformers/all-MiniLM-L6-v2"
                - 本地路径: "C:/path/to/model" 或 "./models/my-model"
            debug: 是否启用调试模式（打印召回和重排结果）
        """
        self.debug = debug
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("RAG 功能需要安装 LangChain 相关依赖")
        
        self.knowledge_base_dir = Path(knowledge_base_dir)
        self.templates_dir = Path(templates_dir)
        self.persist_dir = Path(persist_dir)
        
        # 创建目录
        self.knowledge_base_dir.mkdir(parents=True, exist_ok=True)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化 Embedding 模型
        import sys
        
        # 判断是本地路径还是 HuggingFace 模型名
        
        is_local_path = os.path.exists(embedding_model) or os.path.isabs(embedding_model)
        
        print("正在加载 Embedding 模型（离线模式）...")
        print(f"  模型: {embedding_model}")
        if is_local_path:
            print(f"  使用本地模型路径")
        else:
            print("  从 HuggingFace 缓存加载")
        
        # 临时重定向 stderr 以隐藏模型加载信息
        original_stderr = sys.stderr
        sys.stderr = open(os.devnull, 'w')
        
        try:
            self.embeddings = HuggingFaceEmbeddings(
                model_name=embedding_model,
                model_kwargs={'device': 'cpu', 'local_files_only': True},
                encode_kwargs={'normalize_embeddings': True}
            )
        finally:
            # 恢复 stderr
            sys.stderr.close()
            sys.stderr = original_stderr
        
        print("✓ Embedding 模型加载完成")
        
        # 初始化向量数据库
        self.vectorstore = None
        self._load_or_create_vectorstore()
        
        # 文本分块器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,  # 每块 1000 字符
            chunk_overlap=200,  # 重叠 200 字符
            length_function=len,
            separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""]
        )
    
    def _load_or_create_vectorstore(self):
        """加载或创建向量数据库"""
        import warnings
        warnings.filterwarnings('ignore', category=DeprecationWarning)
        
        if (self.persist_dir / "chroma.sqlite3").exists():
            print("正在连接向量数据库...")
            self.vectorstore = Chroma(
                persist_directory=str(self.persist_dir),
                embedding_function=self.embeddings
            )
            count = self.vectorstore._collection.count()
            print(f"✓ 向量数据库连接成功（已有 {count} 个向量）")
        else:
            print("正在创建新的向量数据库...")
            self.vectorstore = Chroma(
                persist_directory=str(self.persist_dir),
                embedding_function=self.embeddings
            )
            print("✓ 向量数据库创建完成")
    
    def build_knowledge_base(self, force_rebuild: bool = False):
        """
        构建知识库（向量化所有文档）
        
        Args:
            force_rebuild: 是否强制重建
        """
        if force_rebuild:
            print("强制重建知识库...")
            # 清空现有数据库 - 删除所有文档
            if self.vectorstore:
                try:
                    # 获取所有 ID 并删除
                    all_ids = self.vectorstore._collection.get()['ids']
                    if all_ids:
                        self.vectorstore._collection.delete(ids=all_ids)
                        print(f"  已清空 {len(all_ids)} 个向量")
                except Exception as e:
                    print(f"  清空数据库时出错: {e}")
            self._load_or_create_vectorstore()
        
        # 收集所有文档
        documents = []
        
        # 1. 加载分析模板
        print("加载分析模板...")
        template_docs = self._load_templates()
        documents.extend(template_docs)
        print(f"  加载了 {len(template_docs)} 个模板文档")
        
        # 2. 加载历史案例（如果有）
        print("加载历史案例...")
        case_docs = self._load_cases()
        documents.extend(case_docs)
        print(f"  加载了 {len(case_docs)} 个历史案例")
        
        # 3. 加载参考文档（如果有）
        print("加载参考文档...")
        ref_docs = self._load_reference_docs()
        documents.extend(ref_docs)
        print(f"  加载了 {len(ref_docs)} 个参考文档")
        
        if not documents:
            print("警告: 没有找到任何文档")
            return
        
        # 分块
        print(f"对 {len(documents)} 个文档进行分块...")
        chunks = self.text_splitter.split_documents(documents)
        print(f"  生成了 {len(chunks)} 个文本块")
        
        # 向量化并存储
        print("向量化并存储到数据库...")
        self.vectorstore.add_documents(chunks)
        self.vectorstore.persist()
        print(f"知识库构建完成！共 {len(chunks)} 个向量")
    
    def _load_templates(self) -> List[Document]:
        """加载分析模板"""
        documents = []
        
        if not self.templates_dir.exists():
            return documents
        
        for template_file in self.templates_dir.glob("*.md"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 提取模板类型（从文件名）
                template_type = template_file.stem
                
                # 提取标题
                title = "未知模板"
                for line in content.split('\n'):
                    if line.startswith('# '):
                        title = line[2:].strip()
                        break
                
                doc = Document(
                    page_content=content,
                    metadata={
                        'source': str(template_file),
                        'type': 'template',
                        'template_type': template_type,
                        'title': title,
                        'file_name': template_file.name
                    }
                )
                documents.append(doc)
            except Exception as e:
                print(f"  警告: 加载模板 {template_file} 失败: {e}")
        
        return documents
    
    def _load_cases(self) -> List[Document]:
        """加载历史案例"""
        documents = []
        
        cases_dir = self.knowledge_base_dir / "cases"
        if not cases_dir.exists():
            return documents
        
        for case_file in cases_dir.glob("*.md"):
            try:
                with open(case_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 提取 Bug ID
                bug_id = case_file.stem
                
                doc = Document(
                    page_content=content,
                    metadata={
                        'source': str(case_file),
                        'type': 'case',
                        'bug_id': bug_id,
                        'file_name': case_file.name
                    }
                )
                documents.append(doc)
            except Exception as e:
                print(f"  警告: 加载案例 {case_file} 失败: {e}")
        
        return documents
    
    def _load_reference_docs(self) -> List[Document]:
        """加载参考文档"""
        documents = []
        
        docs_dir = self.knowledge_base_dir / "docs"
        if not docs_dir.exists():
            return documents
        
        for doc_file in docs_dir.glob("*.md"):
            try:
                with open(doc_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                doc = Document(
                    page_content=content,
                    metadata={
                        'source': str(doc_file),
                        'type': 'reference',
                        'file_name': doc_file.name
                    }
                )
                documents.append(doc)
            except Exception as e:
                print(f"  警告: 加载文档 {doc_file} 失败: {e}")
        
        return documents
    
    def retrieve(self, 
                 query: str, 
                 top_k: int = 5,
                 filter_type: Optional[str] = None) -> List[Dict]:
        """
        检索相关知识
        
        Args:
            query: 查询文本
            top_k: 返回前 K 个结果
            filter_type: 过滤类型 ('template', 'case', 'reference')
            
        Returns:
            相关文档列表
        """
        if not self.vectorstore:
            print("警告: 向量数据库未初始化")
            return []
        
        # 构建过滤条件
        filter_dict = None
        if filter_type:
            filter_dict = {"type": filter_type}
        
        # 向量检索
        results = self.vectorstore.similarity_search_with_score(
            query,
            k=top_k * 2,  # 先检索更多，后面重排序
            filter=filter_dict
        )
        
        # 格式化结果
        formatted_results = []
        for doc, score in results[:top_k]:
            formatted_results.append({
                'content': doc.page_content,
                'metadata': doc.metadata,
                'similarity_score': float(score)
            })
        
        return formatted_results
    
    def retrieve_with_rerank(self,
                            query: str,
                            bug_description: str,
                            top_k: int = 3) -> List[Dict]:
        """
        检索并重排序
        
        Args:
            query: 查询文本（日志摘要）
            bug_description: Bug 描述
            top_k: 返回前 K 个结果
            
        Returns:
            重排序后的文档列表
        """
        # 组合查询
        combined_query = f"{bug_description}\n\n{query}"
        
        # 检索（召回阶段）
        results = self.retrieve(combined_query, top_k=top_k * 3)
        
        if self.debug:
            print("\n" + "="*80)
            print("[RAG 召回阶段 - Retrieval]")
            print("="*80)
            print(f"查询文本: {combined_query[:200]}...")
            print(f"召回数量: {len(results)}")
            for i, result in enumerate(results, 1):
                metadata = result['metadata']
                print(f"\n【召回 {i}】")
                print(f"  来源: {metadata.get('title', metadata.get('file_name'))}")
                print(f"  类型: {metadata.get('type')}")
                print(f"  相似度: {result['similarity_score']:.4f}")
                print(f"  内容预览: {result['content'][:150]}...")
        
        # 重排序
        reranked = self._rerank(results, bug_description, query)
        
        if self.debug:
            print("\n" + "="*80)
            print("[RAG 重排序阶段 - Rerank]")
            print("="*80)
            for i, result in enumerate(reranked[:top_k], 1):
                metadata = result['metadata']
                print(f"\n【重排 {i}】")
                print(f"  来源: {metadata.get('title', metadata.get('file_name'))}")
                print(f"  类型: {metadata.get('type')}")
                print(f"  原始相似度: {result['similarity_score']:.4f}")
                print(f"  重排分数: {result.get('rerank_score', 0):.4f}")
                print(f"  内容预览: {result['content'][:150]}...")
            print("="*80 + "\n")
        
        return reranked[:top_k]
    
    def _rerank(self, 
                results: List[Dict], 
                bug_description: str,
                log_summary: str) -> List[Dict]:
        """
        重排序检索结果
        
        基于以下因素：
        1. 向量相似度
        2. 关键字匹配
        3. 文档类型权重
        """
        # 提取关键字
        keywords = self._extract_keywords(bug_description + " " + log_summary)
        
        # 计算重排序分数
        for result in results:
            score = result['similarity_score']
            content = result['content'].lower()
            metadata = result['metadata']
            
            # 关键字匹配加分
            keyword_matches = sum(1 for kw in keywords if kw.lower() in content)
            score += keyword_matches * 0.1
            
            # 文档类型权重
            doc_type = metadata.get('type', '')
            if doc_type == 'template':
                score += 0.2  # 模板权重高
            elif doc_type == 'case':
                score += 0.15  # 历史案例次之
            
            result['rerank_score'] = score
        
        # 按重排序分数排序
        results.sort(key=lambda x: x['rerank_score'], reverse=True)
        
        return results
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键字（简单实现）"""
        # 常见的 Audio 关键字
        audio_keywords = [
            'AudioFlinger', 'AudioTrack', 'AudioPolicy', 'AudioRecord',
            'underrun', 'overrun', 'latency', 'buffer', 'HAL',
            'playback', 'recording', 'routing', 'volume', 'mute'
        ]
        
        keywords = []
        text_lower = text.lower()
        for kw in audio_keywords:
            if kw.lower() in text_lower:
                keywords.append(kw)
        
        return keywords
    
    def add_case(self, bug_id: str, analysis_result: str):
        """
        添加新的分析案例到知识库
        
        Args:
            bug_id: Bug ID
            analysis_result: 分析结果（Markdown 格式）
        """
        # 保存案例文件
        cases_dir = self.knowledge_base_dir / "cases"
        cases_dir.mkdir(parents=True, exist_ok=True)
        
        case_file = cases_dir / f"{bug_id}.md"
        with open(case_file, 'w', encoding='utf-8') as f:
            f.write(analysis_result)
        
        # 向量化并添加到数据库
        doc = Document(
            page_content=analysis_result,
            metadata={
                'source': str(case_file),
                'type': 'case',
                'bug_id': bug_id,
                'file_name': case_file.name,
                'added_at': datetime.now().isoformat()
            }
        )
        
        chunks = self.text_splitter.split_documents([doc])
        self.vectorstore.add_documents(chunks)
        self.vectorstore.persist()
        
        print(f"案例 {bug_id} 已添加到知识库")
    
    def get_statistics(self) -> Dict:
        """获取知识库统计信息"""
        if not self.vectorstore:
            return {'total_documents': 0}
        
        total = self.vectorstore._collection.count()
        
        # 统计各类型文档数量
        templates = len(list(self.templates_dir.glob("*.md")))
        cases_dir = self.knowledge_base_dir / "cases"
        cases = len(list(cases_dir.glob("*.md"))) if cases_dir.exists() else 0
        
        return {
            'total_vectors': total,
            'templates': templates,
            'cases': cases,
            'embedding_model': self.embeddings.model_name
        }


if __name__ == '__main__':
    # 测试代码
    print("初始化 RAG 知识库...")
    rag = RAGKnowledgeBase(
        templates_dir="./templates",
        persist_dir="./vector_db"
    )
    
    print("\n构建知识库...")
    rag.build_knowledge_base(force_rebuild=True)
    
    print("\n知识库统计:")
    stats = rag.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n测试检索...")
    query = "AudioFlinger underrun 导致音频卡顿"
    results = rag.retrieve(query, top_k=3)
    
    print(f"\n检索结果 (Top 3):")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result['metadata'].get('title', result['metadata'].get('file_name'))}")
        print(f"   类型: {result['metadata']['type']}")
        print(f"   相似度: {result['similarity_score']:.4f}")
        print(f"   内容预览: {result['content'][:100]}...")

