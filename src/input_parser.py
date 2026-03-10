"""
Markdown 输入解析模块
负责解析用户输入的 Bug 报告 Markdown 文件
"""

import re
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class BugInfo:
    """Bug 信息数据类"""
    
    def __init__(self):
        self.bug_id: str = ""
        self.timestamp: Optional[datetime] = None
        self.time_range: Dict[str, Optional[datetime]] = {
            'start': None,
            'end': None
        }
        self.description: str = ""
        self.keywords: List[str] = []
        self.log_files: List[str] = []  # 支持多个日志文件
        self.device_info: Dict[str, str] = {}
        self.reproduce_steps: List[str] = []
        self.additional_info: str = ""
    
    def __repr__(self):
        return f"BugInfo(id={self.bug_id}, timestamp={self.timestamp}, keywords={self.keywords}, log_files={len(self.log_files)})"


class InputParser:
    """Markdown 输入解析器"""
    
    def __init__(self):
        pass
    
    def parse_file(self, file_path: str) -> BugInfo:
        """
        解析 Markdown 文件
        
        Args:
            file_path: Markdown 文件路径
            
        Returns:
            BugInfo 对象
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return self.parse_content(content)
    
    def parse_content(self, content: str) -> BugInfo:
        """
        解析 Markdown 内容
        
        Args:
            content: Markdown 文本内容
            
        Returns:
            BugInfo 对象
        """
        bug_info = BugInfo()
        
        # 解析基本信息
        bug_info.bug_id = self._extract_field(content, r'\*\*Bug ID\*\*:\s*(.+)')
        
        # 解析时间
        timestamp_str = self._extract_field(content, r'\*\*发生时间\*\*:\s*(.+)')
        if timestamp_str:
            bug_info.timestamp = self._parse_datetime(timestamp_str)
        
        # 解析时间范围
        time_range_str = self._extract_field(content, r'\*\*时间范围\*\*:\s*(.+)')
        if time_range_str:
            bug_info.time_range = self._parse_time_range(time_range_str, bug_info.timestamp)
        
        # 解析 Bug 现象
        bug_info.description = self._extract_section(content, r'## Bug 现象\s*\n(.+?)(?=\n##|\Z)')
        
        # 解析关键字
        keywords_section = self._extract_section(content, r'## 关键字\s*\n(.+?)(?=\n##|\Z)')
        bug_info.keywords = self._parse_list_items(keywords_section)
        
        # 解析日志文件路径（可选）
        log_files_section = self._extract_section(content, r'## 日志文件.*?\n(.+?)(?=\n##|\Z)')
        bug_info.log_files = self._parse_list_items(log_files_section)
        
        # 如果日志文件路径是相对路径，转换为绝对路径
        if bug_info.log_files:
            # 获取输入文件所在目录的父目录（项目根目录）
            project_root = Path(__file__).parent.parent
            absolute_log_files = []
            for log_file in bug_info.log_files:
                log_path = Path(log_file)
                if not log_path.is_absolute():
                    # 相对于项目根目录
                    log_path = project_root / log_file
                absolute_log_files.append(str(log_path))
            bug_info.log_files = absolute_log_files
        
        # 解析设备信息
        device_section = self._extract_section(content, r'## 设备信息.*?\n(.+?)(?=\n##|\Z)')
        bug_info.device_info = self._parse_device_info(device_section)
        
        # 解析复现步骤
        steps_section = self._extract_section(content, r'## 复现步骤.*?\n(.+?)(?=\n##|\Z)')
        bug_info.reproduce_steps = self._parse_numbered_list(steps_section)
        
        # 解析附加信息
        bug_info.additional_info = self._extract_section(content, r'## 附加信息.*?\n(.+?)(?=\n##|\Z)')
        
        return bug_info
    
    def _extract_field(self, content: str, pattern: str) -> str:
        """提取单个字段"""
        match = re.search(pattern, content)
        return match.group(1).strip() if match else ""
    
    def _extract_section(self, content: str, pattern: str) -> str:
        """提取章节内容"""
        match = re.search(pattern, content, re.DOTALL)
        return match.group(1).strip() if match else ""
    
    def _parse_datetime(self, datetime_str: str) -> Optional[datetime]:
        """解析日期时间字符串"""
        datetime_str = datetime_str.strip()
        
        # 支持多种格式
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y/%m/%d %H:%M:%S',
            '%Y/%m/%d %H:%M',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(datetime_str, fmt)
            except ValueError:
                continue
        
        print(f"警告: 无法解析时间格式: {datetime_str}")
        return None
    
    def _parse_time_range(self, time_range_str: str, base_date: Optional[datetime]) -> Dict[str, Optional[datetime]]:
        """解析时间范围"""
        # 格式: HH:MM:SS - HH:MM:SS 或 YYYY-MM-DD HH:MM:SS - YYYY-MM-DD HH:MM:SS
        time_range_str = time_range_str.strip()
        
        if ' - ' in time_range_str:
            start_str, end_str = time_range_str.split(' - ')
            start_str = start_str.strip()
            end_str = end_str.strip()
            
            # 如果只有时间没有日期，使用 base_date
            if base_date and ':' in start_str and len(start_str) <= 8:
                date_str = base_date.strftime('%Y-%m-%d')
                start_str = f"{date_str} {start_str}"
                end_str = f"{date_str} {end_str}"
            
            return {
                'start': self._parse_datetime(start_str),
                'end': self._parse_datetime(end_str)
            }
        
        return {'start': None, 'end': None}
    
    def _parse_list_items(self, content: str) -> List[str]:
        """解析列表项（- 开头）"""
        if not content:
            return []
        
        items = []
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('- '):
                items.append(line[2:].strip())
        
        return items
    
    def _parse_numbered_list(self, content: str) -> List[str]:
        """解析编号列表（1. 开头）"""
        if not content:
            return []
        
        items = []
        for line in content.split('\n'):
            line = line.strip()
            match = re.match(r'^\d+\.\s+(.+)', line)
            if match:
                items.append(match.group(1).strip())
        
        return items
    
    def _parse_device_info(self, content: str) -> Dict[str, str]:
        """解析设备信息"""
        if not content:
            return {}
        
        device_info = {}
        for line in content.split('\n'):
            line = line.strip()
            match = re.match(r'-\s+\*\*(.+?)\*\*:\s*(.+)', line)
            if match:
                key = match.group(1).strip()
                value = match.group(2).strip()
                device_info[key] = value
        
        return device_info


if __name__ == '__main__':
    # 测试解析
    parser = InputParser()
    
    test_content = """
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

## 设备信息（可选）
- **设备型号**: Pixel 6
- **Android 版本**: 13
- **Build 号**: TP1A.220624.014

## 复现步骤（可选）
1. 打开音乐播放器
2. 播放高码率音频文件
3. 切换到后台运行其他应用
"""
    
    bug_info = parser.parse_content(test_content)
    print(bug_info)
    print(f"Bug ID: {bug_info.bug_id}")
    print(f"时间: {bug_info.timestamp}")
    print(f"时间范围: {bug_info.time_range}")
    print(f"描述: {bug_info.description}")
    print(f"关键字: {bug_info.keywords}")
    print(f"设备信息: {bug_info.device_info}")
    print(f"复现步骤: {bug_info.reproduce_steps}")
