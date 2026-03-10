# 快速使用指南

## ✅ 已完成的步骤

1. ✅ Python 已安装（Python 3.14.2）
2. ✅ 项目依赖已安装
3. ✅ 所有模块测试通过

## 🔑 下一步：配置 API Key

### 方式一：临时设置环境变量（推荐用于测试）

在 PowerShell 中运行：
```powershell
$env:OPENAI_API_KEY="sk-your-api-key-here"
```

**注意**：关闭 PowerShell 窗口后此设置会失效。

### 方式二：永久设置环境变量

在 PowerShell 中运行（需要管理员权限）：
```powershell
[System.Environment]::SetEnvironmentVariable('OPENAI_API_KEY', 'sk-your-api-key-here', 'User')
```

设置后需要重启 PowerShell。

### 方式三：直接修改配置文件（最简单）

编辑 `config/config.yaml`，找到这一行：
```yaml
api_key: ${OPENAI_API_KEY}
```

改为：
```yaml
api_key: sk-your-actual-api-key-here
```

⚠️ **重要**：不要将包含真实 API Key 的文件提交到 Git！

## 🚀 运行完整分析

### 1. 不使用 AI（仅过滤日志）

如果暂时没有 API Key，可以先测试日志过滤功能：

```powershell
cd g:/logsearch/src
python log_filter.py
```

### 2. 使用 AI 进行完整分析

配置好 API Key 后，运行：

```powershell
cd g:/logsearch/src
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/sample_logcat.txt
```

### 3. 指定分析模板

```powershell
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/sample_logcat.txt -t audio_playback_issues
```

## 📝 使用自己的日志

### 1. 从 Android 设备导出日志

```bash
# 在 CMD 或 PowerShell 中运行
adb logcat -d > g:/logsearch/logs/my_logcat.txt
```

### 2. 创建 Bug 输入文件

复制模板：
```powershell
Copy-Item g:/logsearch/templates/bug_input_template.md g:/logsearch/inputs/MY-BUG-001.md
```

编辑 `inputs/MY-BUG-001.md`，填写您的 Bug 信息。

### 3. 运行分析

```powershell
cd g:/logsearch/src
python main.py -i ../inputs/MY-BUG-001.md -l ../logs/my_logcat.txt
```

## 📊 查看结果

分析完成后，结果会保存在：
- `filtered/` - 过滤后的日志（Markdown 格式）
- `results/` - AI 分析报告（Markdown 格式）

使用任何 Markdown 编辑器或查看器打开结果文件。

## 🔧 常用命令

```powershell
# 查看帮助
python main.py --help

# 列出所有模板
python main.py --list-templates

# 测试各个模块
python config_manager.py
python input_parser.py
python log_filter.py
python template_manager.py

# 查看已安装的包
pip list
```

## 💡 提示

### PowerShell 环境变量刷新

如果 Python 命令不可用，运行：
```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
```

### 中文显示问题

如果出现中文乱码，运行：
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001
```

### 快速启动脚本

创建 `run.ps1`：
```powershell
# 刷新环境变量
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

# 设置编码
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 进入目录
cd g:/logsearch/src

# 运行分析
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/sample_logcat.txt
```

使用：
```powershell
cd g:/logsearch
.\run.ps1
```

## 📚 更多信息

- 详细使用说明：`README.md`
- 开发文档：`开发文档.md`
- 安装指南：`INSTALL.md`

## 🆘 获取帮助

如果遇到问题：
1. 查看 `INSTALL.md` 中的常见问题
2. 检查 Python 和依赖是否正确安装
3. 确认 API Key 配置正确
4. 查看错误信息并根据提示操作

---

**恭喜！您的 Android Audio Log 智能分析系统已经准备就绪！** 🎉
