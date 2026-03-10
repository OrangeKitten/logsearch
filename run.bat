@echo off
chcp 65001 >nul
cls

echo ============================================================
echo   Android Audio Log 智能分析系统
echo ============================================================
echo.

REM 检查 Python
echo [检查] Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo   × Python 未安装或不在 PATH 中
    echo   请查看 INSTALL.md 安装 Python
    pause
    exit /b 1
)
python --version
echo.

REM 检查依赖
echo [检查] 依赖包...
pip show openai >nul 2>&1
if %errorlevel% neq 0 (
    echo   × 缺少依赖包，正在安装...
    pip install -r requirements.txt
) else (
    echo   √ 所有依赖已安装
)
echo.

echo ============================================================
echo   选择操作
echo ============================================================
echo 1. 运行示例分析（使用示例数据）
echo 2. 列出可用模板
echo 3. 查看帮助信息
echo 4. 自定义分析（从输入文件读取日志路径）
echo 5. 退出
echo.

set /p choice=请选择 (1-5): 

if "%choice%"=="1" goto run_example
if "%choice%"=="2" goto list_templates
if "%choice%"=="3" goto show_help
if "%choice%"=="4" goto custom_analysis
if "%choice%"=="5" goto end
goto invalid_choice

:run_example
echo.
echo [运行] 示例分析...
echo.
cd src
python main.py -i ../inputs/BUG-2026-001.md -l ../logs/sample_logcat.txt
cd ..
goto end_pause

:list_templates
echo.
cd src
python main.py --list-templates
cd ..
goto end_pause

:show_help
echo.
cd src
python main.py --help
cd ..
goto end_pause

:custom_analysis
echo.
echo 提示：日志文件路径将从输入文件的 "## 日志文件" 章节中读取
echo 示例：inputs/BUG-2026-002-multi.md
echo.
set /p input_file=请输入 Bug 输入文件路径（相对于项目根目录）: 
set /p template=请输入模板名称（留空自动选择）: 

echo.
echo [运行] 自定义分析...
echo.

cd src
if "%template%"=="" (
    python main.py -i ../%input_file%
) else (
    python main.py -i ../%input_file% -t %template%
)
cd ..
goto end_pause

:invalid_choice
echo.
echo 无效的选择
goto end_pause

:end_pause
echo.
echo ============================================================
pause
goto :eof

:end
echo 再见！
