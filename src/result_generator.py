"""
结果生成模块
负责生成和保存分析结果
"""

from pathlib import Path
from datetime import datetime
from typing import Dict, Optional


class ResultGenerator:
    """结果生成器"""
    
    def __init__(self, results_dir: str):
        """
        初始化结果生成器
        
        Args:
            results_dir: 结果输出目录
        """
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_result(self, bug_id: str, bug_description: str, 
                       ai_response: str, model_name: str,
                       output_path: str = None) -> str:
        """
        生成分析结果 Markdown 文件
        
        Args:
            bug_id: Bug ID
            bug_description: Bug 描述
            ai_response: AI 返回的分析结果
            model_name: 使用的 AI 模型名称
            output_path: 输出文件路径（可选）
            
        Returns:
            生成的 Markdown 内容
        """
        # 生成文件名
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{bug_id}_analysis_{timestamp}.md"
            output_path = self.results_dir / filename
        else:
            output_path = Path(output_path)
        
        # 构建 Markdown 内容
        markdown = self._build_markdown(bug_id, bug_description, ai_response, model_name)
        
        # 保存文件
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown)
        
        print(f"分析结果已保存到: {output_path}")
        
        return markdown
    
    def _build_markdown(self, bug_id: str, bug_description: str, 
                       ai_response: str, model_name: str) -> str:
        """构建 Markdown 内容"""
        analysis_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        markdown = f"""# Bug 分析报告

## Bug 信息
- **Bug ID**: {bug_id}
- **分析时间**: {analysis_time}
- **分析模型**: {model_name}

## 问题摘要
{bug_description}

---

## AI 分析结果

{ai_response}

---

## 分析说明
本报告由 AI 自动生成，建议结合实际情况进行验证。

**生成工具**: Android Audio Log 智能分析系统
**生成时间**: {analysis_time}
"""
        
        return markdown
    
    def list_results(self, bug_id: str = None) -> list:
        """
        列出分析结果
        
        Args:
            bug_id: 可选，只列出指定 Bug ID 的结果
            
        Returns:
            结果文件路径列表
        """
        if bug_id:
            pattern = f"{bug_id}_analysis_*.md"
        else:
            pattern = "*_analysis_*.md"
        
        results = sorted(self.results_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        return [str(r) for r in results]
    
    def read_result(self, result_path: str) -> str:
        """
        读取分析结果
        
        Args:
            result_path: 结果文件路径
            
        Returns:
            结果内容
        """
        result_path = Path(result_path)
        
        if not result_path.exists():
            raise FileNotFoundError(f"结果文件不存在: {result_path}")
        
        with open(result_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def export_to_html(self, markdown_path: str, html_path: str = None) -> str:
        """
        将 Markdown 结果导出为 HTML（可选功能）
        
        Args:
            markdown_path: Markdown 文件路径
            html_path: HTML 输出路径
            
        Returns:
            HTML 文件路径
        """
        try:
            import markdown
        except ImportError:
            raise ImportError("请安装 markdown 库: pip install markdown")
        
        # 读取 Markdown
        content = self.read_result(markdown_path)
        
        # 转换为 HTML
        html_content = markdown.markdown(content, extensions=['tables', 'fenced_code'])
        
        # 添加 HTML 模板
        html_full = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bug 分析报告</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
            line-height: 1.6;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f6f8fa;
        }}
        .container {{
            background-color: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        h1 {{ color: #24292e; border-bottom: 2px solid #e1e4e8; padding-bottom: 10px; }}
        h2 {{ color: #24292e; margin-top: 30px; }}
        h3 {{ color: #586069; }}
        code {{
            background-color: #f6f8fa;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
        }}
        pre {{
            background-color: #f6f8fa;
            padding: 16px;
            border-radius: 6px;
            overflow-x: auto;
        }}
        pre code {{
            background-color: transparent;
            padding: 0;
        }}
        ul, ol {{ padding-left: 30px; }}
        li {{ margin: 8px 0; }}
        hr {{ border: none; border-top: 1px solid #e1e4e8; margin: 30px 0; }}
    </style>
</head>
<body>
    <div class="container">
        {html_content}
    </div>
</body>
</html>
"""
        
        # 保存 HTML
        if html_path is None:
            html_path = Path(markdown_path).with_suffix('.html')
        else:
            html_path = Path(html_path)
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_full)
        
        print(f"HTML 报告已保存到: {html_path}")
        
        return str(html_path)


if __name__ == '__main__':
    # 测试结果生成
    from pathlib import Path
    
    root_dir = Path(__file__).parent.parent
    results_dir = root_dir / 'results'
    
    generator = ResultGenerator(str(results_dir))
    
    # 生成测试结果
    test_ai_response = """## 根因分析
经过日志分析，问题的根本原因是：
1. AudioFlinger 检测到多次 buffer underrun
2. 线程调度延迟导致音频数据供应不及时

## 解决方案
### 方案 1：增大 Buffer Size（推荐）
- 修改配置文件中的 buffer size 参数
- 预期效果：减少 underrun 发生概率
"""
    
    result = generator.generate_result(
        bug_id="BUG-2026-001",
        bug_description="播放音乐时出现卡顿",
        ai_response=test_ai_response,
        model_name="gpt-4"
    )
    
    print("\n生成的结果:")
    print(result[:500] + "...")
    
    print("\n所有结果:")
    for r in generator.list_results():
        print(f"  - {r}")
