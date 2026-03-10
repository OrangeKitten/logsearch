@echo off
REM Android Audio Log 智能分析系统 - Windows 一键启动脚本

echo ======================================
echo Android Audio Log 智能分析系统
echo ======================================
echo.

REM 检查 Docker 是否安装
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 错误: 未检测到 Docker，请先安装 Docker Desktop
    echo 安装地址: https://www.docker.com/get-started
    pause
    exit /b 1
)

docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 错误: 未检测到 Docker Compose
    pause
    exit /b 1
)

echo ✅ Docker 环境检查通过
echo.

REM 检查 .env 文件
if not exist .env (
    echo ⚠️  未找到 .env 文件，正在从模板创建...
    copy .env.example .env
    echo ✅ 已创建 .env 文件，请根据需要修改配置
    echo.
)

REM 创建必要的目录
echo 📁 创建必要的目录...
if not exist data mkdir data
if not exist logs mkdir logs
if not exist filtered mkdir filtered
if not exist results mkdir results
if not exist knowledge_base mkdir knowledge_base
if not exist vector_db mkdir vector_db
if not exist backend\uploads mkdir backend\uploads
echo ✅ 目录创建完成
echo.

REM 构建并启动服务
echo 🚀 正在启动服务...
echo.

docker-compose up -d --build

echo.
echo ======================================
echo 🎉 服务启动成功！
echo ======================================
echo.
echo 访问地址：
echo   - 前端界面: http://localhost
echo   - 后端 API 文档: http://localhost:8000/docs
echo   - 健康检查: http://localhost:8000/health
echo.
echo 查看日志：
echo   docker-compose logs -f
echo.
echo 停止服务：
echo   docker-compose down
echo.
echo 重启服务：
echo   docker-compose restart
echo.
pause
