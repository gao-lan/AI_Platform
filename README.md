# AI Gateway

AI 聊天网关系统 - 多模型支持、配额管理、使用统计

## 功能特性

### ✅ Phase 1 (MVP) - 当前版本
- [x] 用户注册/登录（JWT 认证）
- [x] 聊天界面 API（非流式 + 流式）
- [x] Token 计数和使用记录
- [x] 每日配额限制（按用户 + 按模型）
- [x] 会话管理（列表、详情、删除）
- [x] 并发安全（PostgreSQL 行锁）
- [x] 预留 Redis 扩展性

### 📋 Phase 2 - 待开发
- [ ] 前端 Vue 3 界面
- [ ] 多模型切换 UI
- [ ] 左侧历史会话列表
- [ ] 超额提醒 UI

### 📋 Phase 3 - 管理后台
- [ ] 管理员面板
- [ ] 用户配额管理
- [ ] 使用报表

### 📋 Phase 4 - LangChain 迁移
- [ ] Provider 抽象接口
- [ ] LangChain 适配器

## 技术架构

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Vue 3     │────▶│   FastAPI    │────▶│ PostgreSQL  │
│   Frontend  │     │   Backend    │     │  Database   │
└─────────────┘     └──────────────┘     └─────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  Dify API    │
                    │  (可扩展)    │
                    └──────────────┘
```

### 核心设计

1. **并发安全**：PostgreSQL `SELECT FOR UPDATE` 行锁防止配额超卖
2. **Redis 扩展**：限流服务抽象接口，后期可无缝切换 Redis
3. **Provider 抽象**：LLM Provider 接口，支持 Dify → LangChain 迁移
4. **配置驱动**：环境变量控制所有行为

## 快速开始

### 前置条件

- Python 3.10+
- **SQLite（默认，零配置）** 或 PostgreSQL 12+
- Node.js 18+（前端）

### 1. 克隆项目

```bash
cd ai-gateway
```

### 2. 后端配置

```bash
cd backend

# 复制环境配置
cp .env.example .env

# 编辑 .env 文件
# - DATABASE_URL: SQLite（默认）或 PostgreSQL
# - DIFY_API_KEY: 你的 Dify API 密钥
# - BACKEND_PORT: 端口（默认 8765，避免与 Dify 冲突）
# - SECRET_KEY: 生成随机密钥
```

### 3. 安装依赖

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 4. 初始化数据库

```bash
# SQLite - 自动创建，无需操作
# PostgreSQL 需要：
# psql -U postgres -c "CREATE DATABASE ai_gateway_dev;"

# 初始化表结构
python init_db.py
```

### 5. 启动后端

```bash
# 开发模式（自动重载，默认 8765 端口）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8765

# 或运行启动脚本
./start.sh
```

访问 http://localhost:8765/docs 查看 API 文档

**⚠️ 端口冲突？** 修改 `.env` 中的 `BACKEND_PORT=8765` 为其他端口

### 6. 前端（待开发）

```bash
cd frontend
npm install
npm run dev
```

## API 使用示例

### 注册用户

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123"
  }'
```

### 登录获取令牌

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123"
  }'
```

### 发送聊天消息

```bash
curl -X POST http://localhost:8000/api/v1/chat/message \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -d '{
    "content": "你好，请介绍一下自己",
    "model_id": "dify-chat"
  }'
```

### 获取会话列表

```bash
curl http://localhost:8000/api/v1/conversations \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 查看使用统计

```bash
curl http://localhost:8000/api/v1/users/me/usage \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 数据库模型

### User（用户）
- 基本信息：username, email, password
- 配额配置：daily_token_limit, daily_request_limit
- 状态：is_active, is_admin

### Conversation（会话）
- 关联用户：user_id
- 模型信息：model_id, model_name
- 时间戳：created_at, last_message_at

### Message（消息）
- 关联会话：conversation_id
- 内容：role (user/assistant), content
- Token 统计：prompt_tokens, completion_tokens, total_tokens

### TokenUsage（Token 使用记录）
- 按天统计：usage_date
- 模型区分：model_id, model_multiplier
- 实际消耗：adjusted_tokens

### RateLimit（限流记录）
- 每日配额：token_limit, request_limit
- 已用额度：token_count, request_count
- 封锁状态：is_blocked

## 配置说明

### 环境变量（.env）

| 变量 | 说明 | 默认值 |
|------|------|--------|
| DATABASE_URL | PostgreSQL 连接字符串 | - |
| DIFY_API_KEY | Dify API 密钥 | - |
| SECRET_KEY | JWT 密钥（生产环境必须修改） | - |
| DEFAULT_DAILY_TOKEN_LIMIT | 默认每日 token 限额 | 10000 |
| DEFAULT_DAILY_REQUEST_LIMIT | 默认每日请求限额 | 100 |
| USE_REDIS | 是否启用 Redis 限流 | false |
| RATE_LIMIT_BACKEND | 限流后端：database\|redis | database |

### 配额配置

支持三级配额：

1. **全局默认**：`.env` 中的 `DEFAULT_*`
2. **用户级**：用户表的 `daily_token_limit`（覆盖全局）
3. **管理员调整**：通过管理 API 动态调整

## 并发控制

### 当前方案（PostgreSQL）

```sql
-- 使用 FOR UPDATE 锁定记录
SELECT * FROM rate_limits
WHERE user_id = ? AND usage_date = ?
FOR UPDATE;
```

**优点**：
- 无需额外服务
- 事务保证原子性
- 适合中等并发（<1000 QPS）

### 未来方案（Redis）

```python
# Redis INCR 原子操作
redis.incr(f"rate_limit:{user_id}:{date}")
redis.expire(key, 86400)  # 24 小时过期
```

**切换方式**：
1. 实现 `RedisRateLimitService` 类
2. 修改配置 `RATE_LIMIT_BACKEND=redis`
3. 无需改动业务代码

## 项目结构

```
ai-gateway/
├── backend/
│   ├── app/
│   │   ├── api/          # API 路由
│   │   ├── core/         # 核心配置
│   │   ├── models/       # 数据库模型
│   │   ├── schemas/      # Pydantic Schemas
│   │   ├── services/     # 业务服务
│   │   └── main.py       # 应用入口
│   ├── tests/            # 测试
│   ├── .env.example      # 环境配置示例
│   ├── requirements.txt  # Python 依赖
│   └── start.sh          # 启动脚本
├── frontend/             # Vue 3 前端（待开发）
├── docs/                 # 文档
└── scripts/              # 工具脚本
```

## 开发计划

### Phase 1 (MVP) ✅
- [x] 后端基础架构
- [x] 用户认证
- [x] 聊天 API
- [x] 配额管理
- [ ] 基础测试

### Phase 2 (前端)
- [ ] Vue 3 项目初始化
- [ ] 登录/注册页面
- [ ] 聊天界面（左侧会话列表，右侧对话）
- [ ] 多模型切换
- [ ] 使用统计展示

### Phase 3 (管理后台)
- [ ] 管理员面板
- [ ] 用户管理
- [ ] 配额调整
- [ ] 使用报表

### Phase 4 (LangChain 迁移)
- [ ] Provider 抽象接口
- [ ] LangChain 适配器
- [ ] 多 Provider 支持

## 常见问题

### Q: 如何修改默认配额？
A: 编辑 `.env` 文件中的 `DEFAULT_DAILY_TOKEN_LIMIT` 和 `DEFAULT_DAILY_REQUEST_LIMIT`

### Q: 如何给用户单独设置配额？
A: 管理员调用 `PUT /api/v1/admin/users/{user_id}/quota`

### Q: 如何切换到 Redis 限流？
A: 
1. 安装 Redis
2. 设置 `USE_REDIS=true` 和 `RATE_LIMIT_BACKEND=redis`
3. 实现 `RedisRateLimitService`

### Q: 如何迁移到 LangChain？
A: 
1. 创建 `LangChainProvider` 实现 `LLMProvider` 接口
2. 修改 `get_llm_provider()` 返回新 Provider
3. 无需改动业务代码

## License

MIT
