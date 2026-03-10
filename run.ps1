# Android Audio Log 分析工具 - 快速启动脚本

# 刷新环境变量
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

# 设置编码为 UTF-8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001 | Out-Null

# 进入项目目录
Set-Location -Path $PSScriptRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Android Audio Log 智能分析系统" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Python
Write-Host "[检查] Python 环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python -V 2>&1
    Write-Host "  ✓ $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Python 未安装或不在 PATH 中" -ForegroundColor Red
    Write-Host "  请查看 INSTALL.md 安装 Python" -ForegroundColor Red
    exit 1
}

# 检查依赖
Write-Host "[检查] 依赖包..." -ForegroundColor Yellow
$requiredPackages = @("openai", "pyyaml", "python-dateutil", "markdown")
$missingPackages = @()

foreach ($package in $requiredPackages) {
    $installed = pip show $package 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        $missingPackages += $package
    }
}

if ($missingPackages.Count -gt 0) {
    Write-Host "  ✗ 缺少依赖包: $($missingPackages -join ', ')" -ForegroundColor Red
    Write-Host "  正在安装..." -ForegroundColor Yellow
    pip install -r requirements.txt
} else {
    Write-Host "  ✓ 所有依赖已安装" -ForegroundColor Green
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  选择操作" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "1. 运行示例分析（使用示例数据）"
Write-Host "2. 列出可用模板"
Write-Host "3. 查看帮助信息"
Write-Host "4. 自定义分析（输入文件路径）"
Write-Host "5. 退出"
Write-Host ""

$choice = Read-Host "请选择 (1-5)"

switch ($choice) {
    "1" {
        Write-Host ""
        Write-Host "[运行] 示例分析..." -ForegroundColor Yellow
        Write-Host ""
        Set-Location src
        python main.py -i ../inputs/BUG-2026-001.md -l ../logs/sample_logcat.txt
        Set-Location ..
    }
    "2" {
        Write-Host ""
        Set-Location src
        python main.py --list-templates
        Set-Location ..
    }
    "3" {
        Write-Host ""
        Set-Location src
        python main.py --help
        Set-Location ..
    }
    "4" {
        Write-Host ""
        $inputFile = Read-Host "请输入 Bug 输入文件路径（相对于项目根目录）"
        $logFile = Read-Host "请输入日志文件路径（相对于项目根目录）"
        $template = Read-Host "请输入模板名称（留空自动选择）"
        
        Write-Host ""
        Write-Host "[运行] 自定义分析..." -ForegroundColor Yellow
        Write-Host ""
        
        Set-Location src
        if ($template) {
            python main.py -i ../$inputFile -l ../$logFile -t $template
        } else {
            python main.py -i ../$inputFile -l ../$logFile
        }
        Set-Location ..
    }
    "5" {
        Write-Host "再见！" -ForegroundColor Green
        exit 0
    }
    default {
        Write-Host "无效的选择" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "按任意键退出..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
