FROM python:3.11-slim

WORKDIR /app

# 复制 requirements
COPY requirements.txt .
COPY ../requirements.txt ./requirements_base.txt

# 安装依赖
RUN pip install --no-cache-dir -r requirements.txt -r requirements_base.txt

# 复制应用代码
COPY . /app/backend
COPY ../src /app/src
COPY ../config /app/config
COPY ../templates /app/templates

WORKDIR /app

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
