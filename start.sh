#!/bin/bash

# Android Audio Log 智能分析系统 - 一键启动脚本

echo "======================================"
echo "Android Audio Log 智能分析系统"
echo "======================================"
echo ""

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误: 未检测到 Docker，请先安装 Docker"
    echo "安装地址: https://www.docker.com/get-started"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误: 未检测到 Docker Compose，请先安装 Docker Compose"
    exit 1
fi

echo "✅ Docker 环境检查通过"
echo ""

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，正在从模板创建..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件，请根据需要修改配置"
    echo ""
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p data logs filtered results knowledge_base vector_db backend/uploads
echo "✅ 目录创建完成"
echo ""

# 构建并启动服务
echo "🚀 正在启动服务..."
echo ""

docker-compose up -d --build

echo ""
echo "======================================"
echo "🎉 服务启动成功！"
echo "======================================"
echo ""
echo "访问地址："
echo "  - 前端界面: http://localhost"
echo "  - 后端 API 文档: http://localhost:8000/docs"
echo "  - 健康检查: http://localhost:8000/health"
echo ""
echo "查看日志："
echo "  docker-compose logs -f"
echo ""
echo "停止服务："
echo "  docker-compose down"
echo ""
echo "重启服务："
echo "  docker-compose restart"
echo ""
