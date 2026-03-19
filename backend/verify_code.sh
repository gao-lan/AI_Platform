#!/bin/bash
# 代码验证脚本（无需数据库）
# 用于验证 Python 代码语法和导入是否正确

set -e

echo "=== AI Gateway 代码验证 ==="
echo ""

cd "$(dirname "$0")"

# 1. 验证 Python 版本
echo "1. 检查 Python 版本..."
python3 --version
echo ""

# 2. 验证依赖安装
echo "2. 检查依赖..."
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -q -r requirements.txt
echo "✅ 依赖已安装"
echo ""

# 3. 验证代码导入（不连接数据库）
echo "3. 验证代码导入..."

# 设置最小化配置（避免连接数据库）
export DATABASE_URL="sqlite:///:memory:"
export SECRET_KEY="test-key"
export JWT_SECRET_KEY="test-jwt-key"
export DIFY_API_KEY="test-key"

python3 -c "
from app.core.config import get_settings
print('✅ 配置模块加载成功')

from app.core.database import Base, engine
print('✅ 数据库模块加载成功')

from app.core.security import get_password_hash, create_access_token
print('✅ 安全模块加载成功')

from app.models import user, conversation, token_usage, rate_limit
print('✅ 数据模型加载成功')

from app.schemas import user as user_schemas, chat as chat_schemas
print('✅ Schema 模块加载成功')

from app.services import rate_limit as rate_limit_service, llm_provider
print('✅ 服务模块加载成功')

from app.api import auth, chat, conversations, users, admin
print('✅ API 路由加载成功')

from app.main import app
print('✅ FastAPI 应用加载成功')
"

echo ""
echo "✅ 所有代码验证通过！"
echo ""
echo "下一步："
echo "1. 配置 .env 文件（数据库连接、Dify API Key）"
echo "2. 创建 PostgreSQL 数据库"
echo "3. 运行：python init_db.py"
echo "4. 启动：uvicorn app.main:app --reload"
