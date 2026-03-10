# 多文件过滤功能说明

## 功能概述

日志分析工具现在支持**同时处理多个日志文件**！你可以一次性分析多个日志文件，系统会自动合并、过滤并生成统一的分析报告。

## 快速开始

### 方式 1: 命令行指定多个文件

```bash
# 分析多个日志文件
python src/main.py -i inputs/BUG-2026-001.md -l logs/system.log logs/audio.log logs/kernel.log
```

### 方式 2: 在输入文件中指定

在你的 Bug 报告 Markdown 文件中添加日志文件列表：

```markdown
## 日志文件（可选）
- logs/system.log
- logs/audio.log
- logs/kernel.log
```

然后运行：
```bash
python src/main.py -i inputs/BUG-2026-001.md -l logs/system.log logs/audio.log logs/kernel.log
```

## 使用示例

### 示例 1: 分析系统级问题

```bash
python src/main.py -i inputs/system_crash.md -l logs/system.log logs/audio.log logs/kernel.log
```

### 示例 2: 分析时间序列问题

```bash
python src/main.py -i inputs/timeline_issue.md -l logs/log_14h.txt logs/log_15h.txt logs/log_16h.txt
```

### 示例 3: 分析多模块问题

```bash
python src/main.py -i inputs/multi_module.md -l logs/audio.log logs/bluetooth.log logs/media.log
```

## 输出格式

多文件模式会生成包含以下内容的分析报告：

1. **总体统计信息**
   - 文件数量
   - 原始总大小
   - 过滤后大小
   - 总日志行数
   - 错误/警告数量

2. **各文件详细统计**
   - 每个文件的原始大小
   - 每个文件的过滤行数
   - 每个文件的错误/警告数量

3. **关键字匹配统计**
   - 所有文件中关键字的总匹配次数

4. **合并的日志内容**
   - 用分隔线清晰标记每个文件
   - 保持原始日志格式

## 功能特点

✅ **自动合并** - 多个日志文件自动合并处理  
✅ **统一过滤** - 使用相同的关键字和时间范围  
✅ **独立统计** - 为每个文件生成独立统计  
✅ **清晰分隔** - 用分隔线标记不同文件的内容  
✅ **错误容忍** - 某个文件不存在不会中断整个流程  

## 测试

运行测试脚本验证功能：

```bash
python tests/test_multi_file.py
```

测试会创建示例日志文件并验证：
- 单文件过滤
- 多文件过滤
- 无关键字过滤
- 缺失文件处理

## 注意事项

1. **文件编码**: 所有日志文件应使用 UTF-8 编码
2. **内存占用**: 处理大量大文件时注意内存使用
3. **时间格式**: 确保所有日志使用相同的时间戳格式
4. **文件顺序**: 日志内容按命令行参数顺序排列

## 更多信息

详细文档请参考：
- [完整使用说明](docs/multi_file_usage.md)
- [测试脚本](tests/test_multi_file.py)
- [示例输入文件](inputs/BUG-2026-002-multi.md)

