#!/bin/bash
# ============================================================
# 她·减脂计划 - 启动脚本（支持开发/生产模式）
# ============================================================
cd "$(dirname "$0")"

echo "🥗 启动「她·减脂计划」..."
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 Python3，请先安装"
    exit 1
fi

# 初始化数据库（首次运行）
python3 -c "from database import init_db; init_db(); print('✅ 数据库就绪')" 2>/dev/null || true

# 判断模式
MODE="${1:-dev}"

if [ "$MODE" = "prod" ]; then
    echo "🏭 生产模式启动"
    # 检查 gunicorn
    if ! command -v gunicorn &> /dev/null; then
        echo "⚠️  未安装 gunicorn，使用 Flask 内置服务器（不推荐生产环境）"
        echo "   安装命令: pip install gunicorn"
        python3 app.py
    else
        gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 120 wsgi:app
    fi
else
    echo "🚀 开发模式启动"
    echo "📱 访问地址: http://localhost:5000"
    echo ""
    echo "按 Ctrl+C 停止服务"
    echo ""
    python3 app.py
fi
