#!/bin/bash
# 后端启动脚本

set -e

echo "=== AI Gateway 后端启动 ==="

# 检查 Python 版本
python3 --version

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt

# 复制环境配置
if [ ! -f ".env" ]; then
    echo "复制环境配置..."
    cp .env.example .env
    echo "请编辑 .env 文件配置数据库和 Dify API 密钥"
fi

# 初始化数据库
echo "初始化数据库..."
python -c "from app.core.database import init_db; init_db()"

# 启动服务
echo "启动服务..."
echo "访问 http://localhost:${BACKEND_PORT:-8765}"
echo "API 文档：http://localhost:${BACKEND_PORT:-8765}/docs"
uvicorn app.main:app --host 0.0.0.0 --port ${BACKEND_PORT:-8765} --reload
