"""
日志过滤模块
负责根据关键字和时间范围过滤日志
"""

import re
import gzip
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, timedelta


class LogFilter:
    """日志过滤器"""
    
    def __init__(self, keywords: List[str] = None, time_range: Dict[str, Optional[datetime]] = None):
        """
        初始化日志过滤器
        
        Args:
            keywords: 关键字列表
            time_range: 时间范围 {'start': datetime, 'end': datetime}
        """
        self.keywords = keywords or []
        self.time_range = time_range or {'start': None, 'end': None}
        self.statistics = {
            'original_size': 0,
            'filtered_size': 0,
            'line_count': 0,
            'error_count': 0,
            'warning_count': 0,
            'keyword_matches': {}
        }
    
    def filter_log_file(self, log_file_path: str, output_path: str = None) -> str:
        """
        过滤单个日志文件
        
        Args:
            log_file_path: 日志文件路径（支持 .gz 压缩文件）
            output_path: 输出文件路径（Markdown 格式）
            
        Returns:
            过滤后的日志内容（Markdown 格式）
        """
        log_file_path = Path(log_file_path)
        
        if not log_file_path.exists():
            raise FileNotFoundError(f"日志文件不存在: {log_file_path}")
        
        # 读取日志文件（支持 .gz 压缩文件）
        log_content = self._read_log_file(log_file_path)
        
        self.statistics['original_size'] = len(log_content)
        
        # 过滤日志
        filtered_lines = self._filter_lines(log_content)
        
        # 生成 Markdown 格式输出
        markdown_output = self._generate_markdown(filtered_lines)
        
        # 保存到文件
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(markdown_output)
        
        return markdown_output
    
    def filter_log_files(self, log_file_paths: List[str], output_path: str = None) -> str:
        """
        过滤多个日志文件（合并处理）
        
        Args:
            log_file_paths: 日志文件路径列表
            output_path: 输出文件路径（Markdown 格式）
            
        Returns:
            过滤后的日志内容（Markdown 格式）
        """
        if not log_file_paths:
            raise ValueError("日志文件列表不能为空")
        
        # 重置统计信息
        self.statistics = {
            'original_size': 0,
            'filtered_size': 0,
            'line_count': 0,
            'error_count': 0,
            'warning_count': 0,
            'keyword_matches': {},
            'file_count': len(log_file_paths),
            'file_stats': {}
        }
        
        # 初始化关键字匹配统计
        for keyword in self.keywords:
            self.statistics['keyword_matches'][keyword] = 0
        
        all_filtered_lines = []
        
        # 逐个处理日志文件
        for log_file_path in log_file_paths:
            log_file_path = Path(log_file_path)
            
            if not log_file_path.exists():
                print(f"警告: 日志文件不存在，跳过: {log_file_path}")
                continue
            
            print(f"  处理文件: {log_file_path.name}")
            
            # 读取日志文件（支持 .gz 压缩文件）
            log_content = self._read_log_file(log_file_path)
            
            file_original_size = len(log_content)
            self.statistics['original_size'] += file_original_size
            
            # 过滤日志（临时保存统计信息）
            old_stats = self.statistics.copy()
            filtered_lines = self._filter_lines(log_content)
            
            # 记录单个文件的统计信息
            self.statistics['file_stats'][str(log_file_path)] = {
                'original_size': file_original_size,
                'filtered_lines': len(filtered_lines),
                'error_count': self.statistics['error_count'] - old_stats.get('error_count', 0),
                'warning_count': self.statistics['warning_count'] - old_stats.get('warning_count', 0)
            }
            
            # 添加文件分隔标记
            if all_filtered_lines:
                all_filtered_lines.append("")
                all_filtered_lines.append(f"{'='*80}")
                all_filtered_lines.append(f"文件: {log_file_path.name}")
                all_filtered_lines.append(f"{'='*80}")
                all_filtered_lines.append("")
            else:
                all_filtered_lines.append(f"{'='*80}")
                all_filtered_lines.append(f"文件: {log_file_path.name}")
                all_filtered_lines.append(f"{'='*80}")
                all_filtered_lines.append("")
            
            all_filtered_lines.extend(filtered_lines)
        
        # 更新总体统计
        self.statistics['line_count'] = len([line for line in all_filtered_lines if line and not line.startswith('=')])
        self.statistics['filtered_size'] = sum(len(line) for line in all_filtered_lines)
        
        # 生成 Markdown 格式输出
        markdown_output = self._generate_markdown_multi(all_filtered_lines)
        
        # 保存到文件
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(markdown_output)
        
        return markdown_output
    
    def _read_log_file(self, log_file_path: Path) -> str:
        """
        读取日志文件，支持 .gz 压缩文件
        
        Args:
            log_file_path: 日志文件路径
            
        Returns:
            日志文件内容
        """
        if log_file_path.suffix == '.gz':
            # 读取 gzip 压缩文件
            with gzip.open(log_file_path, 'rt', encoding='utf-8', errors='ignore') as f:
                return f.read()
        else:
            # 读取普通文本文件
            with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
    
    def _filter_lines(self, log_content: str) -> List[str]:
        """过滤日志行"""
        lines = log_content.split('\n')
        filtered_lines = []
        
        # 初始化关键字匹配统计
        for keyword in self.keywords:
            self.statistics['keyword_matches'][keyword] = 0
        
        for line in lines:
            # 解析日志时间
            log_time = self._parse_log_timestamp(line)
            
            # 时间范围过滤
            if self.time_range['start'] and self.time_range['end']:
                if log_time:
                    if not (self.time_range['start'] <= log_time <= self.time_range['end']):
                        continue
            
            # 关键字过滤
            if self.keywords:
                matched = False
                for keyword in self.keywords:
                    if keyword.lower() in line.lower():
                        matched = True
                        self.statistics['keyword_matches'][keyword] += 1
                        break
                
                if not matched:
                    continue
            
            # 统计错误和警告
            if ' E ' in line or 'ERROR' in line or 'FATAL' in line:
                self.statistics['error_count'] += 1
            if ' W ' in line or 'WARN' in line:
                self.statistics['warning_count'] += 1
            
            filtered_lines.append(line)
        
        self.statistics['line_count'] = len(filtered_lines)
        self.statistics['filtered_size'] = sum(len(line) for line in filtered_lines)
        
        return filtered_lines
    
    def _parse_log_timestamp(self, log_line: str) -> Optional[datetime]:
        """
        解析日志时间戳
        支持常见的 Android logcat 格式
        """
        # Android logcat 格式: 01-17 14:29:45.123
        match = re.match(r'^(\d{2})-(\d{2})\s+(\d{2}):(\d{2}):(\d{2})\.(\d{3})', log_line)
        if match:
            month, day, hour, minute, second, millisecond = match.groups()
            
            # 使用当前年份（或从时间范围推断）
            year = datetime.now().year
            if self.time_range['start']:
                year = self.time_range['start'].year
            
            try:
                return datetime(year, int(month), int(day), int(hour), int(minute), int(second))
            except ValueError:
                return None
        
        # 其他格式可以在这里添加
        return None
    
    def _generate_markdown(self, filtered_lines: List[str]) -> str:
        """生成 Markdown 格式输出（单文件）"""
        markdown = "# 过滤后的日志\n\n"
        
        # 统计信息
        markdown += "## 统计信息\n"
        markdown += f"- **原始大小**: {self.statistics['original_size'] / 1024:.2f} KB\n"
        markdown += f"- **过滤后大小**: {self.statistics['filtered_size'] / 1024:.2f} KB\n"
        markdown += f"- **日志行数**: {self.statistics['line_count']}\n"
        
        if self.time_range['start'] and self.time_range['end']:
            markdown += f"- **时间范围**: {self.time_range['start'].strftime('%Y-%m-%d %H:%M:%S')} - {self.time_range['end'].strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        markdown += f"- **错误数量**: {self.statistics['error_count']}\n"
        markdown += f"- **警告数量**: {self.statistics['warning_count']}\n"
        markdown += "\n"
        
        # 关键字匹配统计
        if self.statistics['keyword_matches']:
            markdown += "## 关键字匹配统计\n"
            for keyword, count in self.statistics['keyword_matches'].items():
                markdown += f"- {keyword}: {count} 次\n"
            markdown += "\n"
        
        # 日志内容
        markdown += "## 日志内容\n"
        markdown += "```\n"
        markdown += '\n'.join(filtered_lines)
        markdown += "\n```\n"
        
        return markdown
    
    def _generate_markdown_multi(self, filtered_lines: List[str]) -> str:
        """生成 Markdown 格式输出（多文件）"""
        markdown = "# 过滤后的日志（多文件合并）\n\n"
        
        # 统计信息
        markdown += "## 统计信息\n"
        markdown += f"- **文件数量**: {self.statistics.get('file_count', 0)}\n"
        markdown += f"- **原始总大小**: {self.statistics['original_size'] / 1024:.2f} KB\n"
        markdown += f"- **过滤后大小**: {self.statistics['filtered_size'] / 1024:.2f} KB\n"
        markdown += f"- **日志行数**: {self.statistics['line_count']}\n"
        
        if self.time_range['start'] and self.time_range['end']:
            markdown += f"- **时间范围**: {self.time_range['start'].strftime('%Y-%m-%d %H:%M:%S')} - {self.time_range['end'].strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        markdown += f"- **错误数量**: {self.statistics['error_count']}\n"
        markdown += f"- **警告数量**: {self.statistics['warning_count']}\n"
        markdown += "\n"
        
        # 各文件统计
        if self.statistics.get('file_stats'):
            markdown += "## 各文件统计\n"
            for file_path, stats in self.statistics['file_stats'].items():
                file_name = Path(file_path).name
                markdown += f"\n### {file_name}\n"
                markdown += f"- **原始大小**: {stats['original_size'] / 1024:.2f} KB\n"
                markdown += f"- **过滤行数**: {stats['filtered_lines']}\n"
                markdown += f"- **错误数量**: {stats['error_count']}\n"
                markdown += f"- **警告数量**: {stats['warning_count']}\n"
            markdown += "\n"
        
        # 关键字匹配统计
        if self.statistics['keyword_matches']:
            markdown += "## 关键字匹配统计（总计）\n"
            for keyword, count in self.statistics['keyword_matches'].items():
                markdown += f"- {keyword}: {count} 次\n"
            markdown += "\n"
        
        # 日志内容
        markdown += "## 日志内容\n"
        markdown += "```\n"
        markdown += '\n'.join(filtered_lines)
        markdown += "\n```\n"
        
        return markdown
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        return self.statistics


if __name__ == '__main__':
    # 测试日志过滤
    test_log = """01-17 14:29:45.123  1234  1234 E AudioFlinger: underrun detected
01-17 14:29:45.456  1234  1234 W AudioTrack: high latency warning
01-17 14:29:46.789  1234  1234 E AudioFlinger: buffer underflow
01-17 14:29:47.000  1234  1234 I SystemServer: normal operation
01-17 14:30:00.000  1234  1234 E AudioPolicy: routing error
"""
    
    # 创建测试日志文件
    test_log_path = Path('test_log.txt')
    with open(test_log_path, 'w', encoding='utf-8') as f:
        f.write(test_log)
    
    # 测试过滤
    time_range = {
        'start': datetime(2026, 1, 17, 14, 29, 0),
        'end': datetime(2026, 1, 17, 14, 31, 0)
    }
    
    filter = LogFilter(
        keywords=['AudioFlinger', 'AudioTrack', 'AudioPolicy'],
        time_range=time_range
    )
    
    result = filter.filter_log_file(str(test_log_path))
    print(result)
    print("\n统计信息:", filter.get_statistics())
    
    # 清理测试文件
    test_log_path.unlink()
