# 多日志文件过滤功能使用说明

## 功能概述

日志过滤模块现在支持同时处理多个日志文件，可以将多个日志文件合并过滤，生成统一的分析报告。

## 使用方法

### 1. 命令行方式

#### 单个日志文件（原有方式）
```bash
python src/main.py -i inputs/BUG-2026-001.md -l logs/logcat.txt
```

#### 多个日志文件（新功能）
```bash
python src/main.py -i inputs/BUG-2026-001.md -l logs/system.log logs/audio.log logs/kernel.log
```

#### 使用通配符
```bash
# Windows PowerShell
python src/main.py -i inputs/BUG-2026-001.md -l (Get-ChildItem logs/*.log).FullName

# Linux/Mac
python src/main.py -i inputs/BUG-2026-001.md -l logs/*.log
```

### 2. 在 Bug 输入文件中指定日志文件

你可以在 Bug 输入的 Markdown 文件中添加 `## 日志文件` 章节：

```markdown
## 日志文件（可选）
- logs/system.log
- logs/audio.log
- logs/kernel.log
```

这样可以记录需要分析的日志文件列表，便于后续追溯。

### 3. 代码调用方式

```python
from log_filter import LogFilter

# 创建过滤器
log_filter = LogFilter(
    keywords=['AudioFlinger', 'AudioTrack', 'ERROR'],
    time_range={'start': start_time, 'end': end_time}
)

# 过滤多个文件
log_files = [
    'logs/system.log',
    'logs/audio.log',
    'logs/kernel.log'
]

filtered_log = log_filter.filter_log_files(
    log_file_paths=log_files,
    output_path='filtered/result.md'
)

# 获取统计信息
stats = log_filter.get_statistics()
print(f"处理了 {stats['file_count']} 个文件")
print(f"总行数: {stats['line_count']}")
```

## 输出格式

### 多文件过滤输出示例

```markdown
# 过滤后的日志（多文件合并）

## 统计信息
- **文件数量**: 3
- **原始总大小**: 1024.50 KB
- **过滤后大小**: 256.30 KB
- **日志行数**: 1523
- **错误数量**: 45
- **警告数量**: 128

## 各文件统计

### system.log
- **原始大小**: 512.20 KB
- **过滤行数**: 823
- **错误数量**: 23
- **警告数量**: 67

### audio.log
- **原始大小**: 412.10 KB
- **过滤行数**: 567
- **错误数量**: 18
- **警告数量**: 45

### kernel.log
- **原始大小**: 100.20 KB
- **过滤行数**: 133
- **错误数量**: 4
- **警告数量**: 16

## 关键字匹配统计（总计）
- AudioFlinger: 234 次
- AudioTrack: 156 次
- ERROR: 45 次

## 日志内容
```
================================================================================
文件: system.log
================================================================================

01-23 14:08:00.123  1234  1234 E AudioFlinger: underrun detected
...

================================================================================
文件: audio.log
================================================================================

01-23 14:08:01.456  1234  1234 W AudioTrack: high latency warning
...

================================================================================
文件: kernel.log
================================================================================

01-23 14:08:02.789  1234  1234 E Kernel: audio buffer overflow
...
```
```

## 功能特点

### 1. 自动文件分隔
- 每个日志文件的内容会用分隔线标记
- 清晰显示每条日志来自哪个文件

### 2. 独立统计
- 为每个文件生成独立的统计信息
- 同时提供总体统计数据

### 3. 统一过滤
- 使用相同的关键字和时间范围过滤所有文件
- 关键字匹配统计会累加所有文件的结果

### 4. 错误处理
- 如果某个文件不存在，会显示警告并跳过
- 不会因为单个文件错误而中断整个处理流程

## 使用场景

### 场景 1: 系统级问题分析
需要同时查看系统日志、音频日志和内核日志：
```bash
python src/main.py -i inputs/system_issue.md -l logs/system.log logs/audio.log logs/kernel.log
```

### 场景 2: 时间序列分析
分析不同时间段的日志文件：
```bash
python src/main.py -i inputs/timeline_issue.md -l logs/log_14h.txt logs/log_15h.txt logs/log_16h.txt
```

### 场景 3: 多模块问题
同时分析多个模块的日志：
```bash
python src/main.py -i inputs/multi_module.md -l logs/audio.log logs/bluetooth.log logs/media.log
```

## 注意事项

1. **文件大小**: 处理多个大文件时注意内存占用
2. **文件编码**: 所有文件应使用 UTF-8 编码
3. **时间格式**: 确保所有日志文件使用相同的时间戳格式
4. **文件顺序**: 日志内容会按照命令行参数的顺序排列

## API 参考

### LogFilter.filter_log_files()

```python
def filter_log_files(self, log_file_paths: List[str], output_path: str = None) -> str:
    """
    过滤多个日志文件（合并处理）
    
    Args:
        log_file_paths: 日志文件路径列表
        output_path: 输出文件路径（Markdown 格式）
        
    Returns:
        过滤后的日志内容（Markdown 格式）
    """
```

### 统计信息字段

多文件模式下，`get_statistics()` 返回的字典包含以下额外字段：

- `file_count`: 处理的文件数量
- `file_stats`: 各文件的详细统计信息字典
  - `original_size`: 原始文件大小
  - `filtered_lines`: 过滤后的行数
  - `error_count`: 错误数量
  - `warning_count`: 警告数量

## 示例

完整示例请参考：
- 输入文件: `inputs/BUG-2026-002-multi.md`
- 测试脚本: `tests/test_multi_file.py`

