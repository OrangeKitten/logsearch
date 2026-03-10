"""
模板管理模块
负责读取和管理分析模板
"""

from pathlib import Path
from typing import List, Dict, Optional


class TemplateManager:
    """模板管理器"""
    
    def __init__(self, templates_dir: str):
        """
        初始化模板管理器
        
        Args:
            templates_dir: 模板目录路径
        """
        self.templates_dir = Path(templates_dir)
        
        if not self.templates_dir.exists():
            raise FileNotFoundError(f"模板目录不存在: {self.templates_dir}")
    
    def list_templates(self) -> List[str]:
        """
        列出所有可用的模板
        
        Returns:
            模板文件名列表
        """
        templates = []
        for file in self.templates_dir.glob('*.md'):
            if file.name != 'bug_input_template.md':  # 排除输入模板
                templates.append(file.stem)
        
        return sorted(templates)
    
    def load_template(self, template_name: str) -> str:
        """
        加载指定的模板
        
        Args:
            template_name: 模板名称（不含扩展名）、完整文件名或相对路径
            
        Returns:
            模板内容
        """
        # 处理路径，移除可能的 templates 前缀
        template_name = template_name.replace('\\', '/')  # 统一路径分隔符
        
        # 如果用户输入了 templates/ 开头的路径，去掉这个前缀
        if template_name.startswith('templates/'):
            template_name = template_name[len('templates/'):]
        
        # 如果没有扩展名，添加 .md
        if not template_name.endswith('.md'):
            template_name = f"{template_name}.md"
        
        # 只取文件名部分（去掉可能的路径）
        template_name = Path(template_name).name
        
        template_path = self.templates_dir / template_name
        
        if not template_path.exists():
            raise FileNotFoundError(f"模板文件不存在: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def auto_select_template(self, keywords: List[str], description: str) -> Optional[str]:
        """
        根据关键字和描述自动选择合适的模板
        
        Args:
            keywords: 关键字列表
            description: Bug 描述
            
        Returns:
            模板名称，如果无法确定则返回 None
        """
        # 定义模板匹配规则
        template_rules = {
            'audio_playback_issues': ['播放', '卡顿', '爆音', '延迟', '无声', 'playback', 'underrun', 'latency'],
            'audio_recording_issues': ['录音', '录制', '权限', 'record', 'permission'],
        }
        
        # 合并关键字和描述进行匹配
        text = ' '.join(keywords + [description]).lower()
        
        # 计算每个模板的匹配分数
        scores = {}
        for template_name, rules in template_rules.items():
            score = sum(1 for rule in rules if rule.lower() in text)
            if score > 0:
                scores[template_name] = score
        
        # 返回得分最高的模板
        if scores:
            return max(scores, key=scores.get)
        
        # 默认返回播放问题模板
        return 'audio_playback_issues'
    
    def get_template_info(self, template_name: str) -> Dict[str, str]:
        """
        获取模板信息
        
        Args:
            template_name: 模板名称
            
        Returns:
            模板信息字典
        """
        content = self.load_template(template_name)
        
        # 提取标题（第一行 # 开头）
        lines = content.split('\n')
        title = lines[0].strip('# ').strip() if lines else template_name
        
        # 提取问题分类
        categories = []
        in_category_section = False
        for line in lines:
            if '## 问题分类' in line:
                in_category_section = True
                continue
            if in_category_section:
                if line.startswith('##'):
                    break
                if line.strip().startswith(('1.', '2.', '3.', '4.')):
                    categories.append(line.strip().split('.', 1)[1].strip())
        
        return {
            'name': template_name,
            'title': title,
            'categories': categories,
            'path': str(self.templates_dir / f"{template_name}.md")
        }


if __name__ == '__main__':
    # 测试模板管理
    import sys
    from pathlib import Path
    
    # 获取项目根目录
    root_dir = Path(__file__).parent.parent
    templates_dir = root_dir / 'templates'
    
    manager = TemplateManager(str(templates_dir))
    
    print("可用模板:")
    for template in manager.list_templates():
        print(f"  - {template}")
    
    print("\n自动选择模板:")
    template = manager.auto_select_template(['AudioFlinger', 'underrun'], '播放音乐时出现卡顿')
    print(f"  选择: {template}")
    
    if template:
        print(f"\n模板信息:")
        info = manager.get_template_info(template)
        print(f"  标题: {info['title']}")
        print(f"  分类: {info['categories']}")
        
        print(f"\n模板内容预览:")
        content = manager.load_template(template)
        print(content[:500] + "...")
