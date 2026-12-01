FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 持久化路径（Railway Volume 挂载在 /app/data）
ENV DATABASE_PATH=/app/data/fitness.db
ENV UPLOAD_DIR=/app/data/uploads
RUN mkdir -p /app/data/uploads

# 暴露端口
EXPOSE 5000

# 启动命令（Railway 会注入 PORT 环境变量）
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 120 wsgi:app"]
