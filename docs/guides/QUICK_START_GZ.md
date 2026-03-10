# 快速使用指南 - .gz 文件 & 自动读取日志路径

## 🚀 快速开始

### 方式 1: 使用 run.bat（推荐）

1. **双击运行** `run.bat`
2. **选择** `4` - 自定义分析
3. **输入** Bug 文件路径：`inputs/BUG-2026-002-multi.md`
4. **回车**（模板自动选择）
5. **完成！**

### 方式 2: 命令行

```bash
# 最简单的方式 - 日志路径自动从输入文件读取
python src/main.py -i inputs/BUG-2026-002-multi.md
```

## 📝 准备输入文件

在你的 Bug 报告 Markdown 文件中添加日志文件路径：

```markdown
# Bug 报告

## 基本信息
- **Bug ID**: BUG-2026-XXX
- **发生时间**: 2026-01-28 14:00:00
- **时间范围**: 14:00:00 - 14:05:00

## Bug 现象
描述问题现象...

## 关键字
- AudioFlinger
- AudioTrack
- ERROR

## 日志文件
- logs/system.log.gz
- logs/audio.log.gz
- logs/kernel.log.gz

## 设备信息（可选）
...
```

**重点：** `## 日志文件` 章节中列出所有需要分析的日志文件路径（相对于项目根目录）

## 📦 支持的文件格式

✅ `.txt` - 普通文本文件
✅ `.log` - 日志文件
✅ `.gz` - gzip 压缩文件（**自动解压**）

## 💡 使用示例

### 示例 1: 分析压缩日志

**输入文件：** `inputs/audio_issue.md`
```markdown
## 日志文件
- logs/logcat_20260128.log.gz
```

**运行：**
```bash
python src/main.py -i inputs/audio_issue.md
```

### 示例 2: 分析多个压缩日志

**输入文件：** `inputs/system_crash.md`
```markdown
## 日志文件
- logs/system_20260128.log.gz
- logs/audio_20260128.log.gz
- logs/kernel_20260128.log.gz
```

**运行：**
```bash
python src/main.py -i inputs/system_crash.md
```

### 示例 3: 指定分析模板

```bash
python src/main.py -i inputs/volume_issue.md -t audio_volume_issues
```

### 示例 4: 命令行指定日志（覆盖输入文件）

```bash
# 命令行参数优先级更高
python src/main.py -i inputs/bug.md -l logs/custom.log.gz
```

## 🎯 工作流程

```
1. 创建 Bug 输入文件
   └─ 在 inputs/ 目录下创建 .md 文件
   └─ 添加 "## 日志文件" 章节
   └─ 列出所有日志文件路径

2. 准备日志文件
   └─ 将日志文件放在 logs/ 目录
   └─ 可以是 .txt, .log, 或 .gz 格式

3. 运行分析
   └─ 方式 A: 双击 run.bat，选择 4
   └─ 方式 B: python src/main.py -i inputs/xxx.md

4. 查看结果
   └─ 过滤日志: filtered/BUG-XXX_filtered.md
   └─ 分析报告: results/BUG-XXX_analysis_*.md
```

## 📂 目录结构

```
logsearch/
├── inputs/                          # Bug 输入文件
│   ├── BUG-2026-001.md
│   └── BUG-2026-002-multi.md       # 示例：包含多个 .gz 日志
├── logs/                            # 日志文件
│   ├── 0001_logcat.log.gz          # 压缩日志
│   ├── 0003_logcat.log.gz
│   └── 0004_logcat.log.gz
├── filtered/                        # 过滤后的日志
│   └── BUG-2026-002_filtered.md
├── results/                         # AI 分析结果
│   └── BUG-2026-002_analysis_*.md
└── run.bat                          # 启动脚本
```

## ⚙️ 配置说明

### 日志文件路径规则

1. **相对路径**（推荐）
   ```markdown
   ## 日志文件
   - logs/system.log.gz
   - logs/audio.log.gz
   ```
   相对于项目根目录（`logsearch/`）

2. **绝对路径**
   ```markdown
   ## 日志文件
   - C:/Users/xxx/Desktop/logs/system.log.gz
   ```

### 关键字配置

在输入文件中指定关键字，用于过滤日志：

```markdown
## 关键字
- AudioFlinger
- AudioTrack
- underrun
- ERROR
- FATAL
```

### 时间范围配置

```markdown
## 基本信息
- **发生时间**: 2026-01-28 14:00:00
- **时间范围**: 14:00:00 - 14:05:00
```

## 🔧 高级用法

### 1. 混合使用命令行和输入文件

```bash
# 输入文件中有日志路径，但命令行覆盖
python src/main.py -i inputs/bug.md -l logs/other.log.gz
```

### 2. 只使用命令行（不依赖输入文件）

```bash
# 传统方式仍然有效
python src/main.py -i inputs/bug.md -l logs/log1.gz logs/log2.gz logs/log3.gz
```

### 3. 查看所有可用模板

```bash
python src/main.py --list-templates
```

### 4. 查看帮助信息

```bash
python src/main.py --help
```

## ❓ 常见问题

### Q1: 日志文件路径写错了怎么办？
**A:** 程序会显示警告并跳过不存在的文件，继续处理其他文件。

### Q2: .gz 文件很大，会不会很慢？
**A:** 程序会自动解压并过滤，只保留匹配关键字的日志行，通常很快。

### Q3: 可以混合使用 .gz 和普通文件吗？
**A:** 可以！程序会自动识别文件类型。

### Q4: 输入文件中没有 "## 日志文件" 章节怎么办？
**A:** 必须在命令行使用 `-l` 参数指定日志文件。

### Q5: 命令行和输入文件都指定了日志，用哪个？
**A:** 命令行参数优先级更高。

## 📊 性能提示

1. **使用 .gz 压缩** - 节省 80-90% 磁盘空间
2. **合理设置关键字** - 减少过滤后的日志量
3. **设置时间范围** - 只分析相关时间段的日志
4. **分批处理** - 超大日志可以分成多个文件

## 🎉 总结

现在你可以：
- ✅ 直接处理 .gz 压缩日志文件
- ✅ 在输入文件中管理日志路径
- ✅ 使用 run.bat 快速启动分析
- ✅ 不需要每次都手动输入路径

**开始使用：**
```bash
# 1. 编辑输入文件，添加日志路径
# 2. 运行命令
python src/main.py -i inputs/BUG-2026-002-multi.md

# 或者使用 run.bat
run.bat
```

享受更高效的日志分析体验！🚀

