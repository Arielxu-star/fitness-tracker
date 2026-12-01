# 部署指南

## 方式一：Docker 部署（推荐）

### 1. 构建并启动
```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env，设置 SECRET_KEY
nano .env

# 启动
docker-compose up -d
```

### 2. 查看日志
```bash
docker-compose logs -f
```

### 3. 停止
```bash
docker-compose down
```

---

## 方式二：传统部署（Gunicorn + Nginx）

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置环境变量
```bash
export SECRET_KEY="your-secret-key-here"
export FLASK_DEBUG=false
```

### 3. 启动应用
```bash
# 前台运行
gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 120 wsgi:app

# 后台运行
nohup gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 120 wsgi:app > app.log 2>&1 &
```

### 4. Nginx 反向代理配置
```nginx
server {
    listen 80;
    server_name your-domain.com;

    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 5. HTTPS（Let's Encrypt）
```bash
certbot --nginx -d your-domain.com
```

---

## 方式三：美团内部部署

### 1. 构建镜像
```bash
docker build -t fitness-tracker:latest .
```

### 2. 推送镜像
```bash
docker tag fitness-tracker:latest <registry>/fitness-tracker:latest
docker push <registry>/fitness-tracker:latest
```

### 3. 配置说明
- 数据库使用 SQLite，数据持久化在 `/app/data/fitness.db`
- 上传文件持久化在 `/app/uploads/`
- 视觉识别配置在 `/app/config.json`
- 建议通过环境变量注入 `SECRET_KEY`

---

## 安全注意事项

1. **必须修改 SECRET_KEY**：使用强随机字符串
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```

2. **数据库备份**：定期备份 `fitness.db`
   ```bash
   cp fitness.db fitness_backup_$(date +%Y%m%d).db
   ```

3. **HTTPS**：生产环境必须启用 HTTPS

4. **访问控制**：建议配合 Nginx basic_auth 或 IP 白名单

---

## 端口说明

| 服务 | 端口 | 说明 |
|------|------|------|
| Web 应用 | 5000 | Flask/Gunicorn |
| Nginx | 80/443 | 反向代理（可选） |
