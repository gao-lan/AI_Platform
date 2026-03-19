# Windows 本地验证指南

## 快速开始（5 分钟，零配置！）

### 1. 从 Workspace 拉取代码

```powershell
# 打开 PowerShell 或 Git Bash
cd C:\Users\你的用户名\Projects  # 或你常用的代码目录

# 从 workspace 拉取代码
# 如果 Git 路径不通，直接从 workspace 复制整个文件夹
# 复制 ai-gateway 文件夹到你的 Windows 目录
```

**如果 Git 路径不通**，直接复制文件夹：
```
从：/home/admin/openclaw/workspace/ai-gateway
到：C:\Users\你的用户名\Projects\ai-gateway
```

### 2. 配置（默认 SQLite，无需数据库！）

```powershell
cd ai-gateway\backend

# 复制配置文件
copy .env.example .env

# 用记事本或 VS Code 编辑 .env 文件
notepad .env
```

**默认配置已优化，只需修改 Dify API Key：**

```ini
# 数据库 - 默认 SQLite（零配置！）
DATABASE_URL=sqlite:///./dev.db

# 端口 - 默认 8765（避免与 Dify 的 8000/8001 冲突）
BACKEND_PORT=8765

# Dify API 密钥（如果没有，暂时留空）
DIFY_API_KEY=你的-dify-api-key

# 密钥（开发环境可以保留默认）
SECRET_KEY=dev-secret-key
JWT_SECRET_KEY=dev-jwt-secret-key
```

**⚠️ 端口冲突？** 修改 `BACKEND_PORT=8765` 为其他值（如 8888、9000）

### 3. 安装依赖

```powershell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 4. 初始化数据库（SQLite 自动创建）

```powershell
# 运行初始化脚本
python init_db.py
```

看到以下输出表示成功：
```
✅ 数据库表创建成功！

创建的表:
  - users
  - conversations
  - messages
  - token_usages
  - rate_limits
```

### 5. 启动服务

```powershell
# 开发模式（自动重载，8765 端口）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8765
```

看到以下输出表示成功：
```
INFO:     Uvicorn running on http://0.0.0.0:8765
INFO:     Application startup complete.
```

### 6. 验证服务

**浏览器访问：**
- http://localhost:8765 - 根页面
- http://localhost:8765/docs - API 文档（Swagger UI）
- http://localhost:8765/health - 健康检查

**测试 API（使用 Swagger UI）：**

1. 打开 http://localhost:8000/docs
2. 展开 `POST /api/v1/auth/register`
3. 点击 "Try it out"
4. 填写请求体：
   ```json
   {
     "username": "testuser",
     "email": "test@example.com",
     "password": "password123"
   }
   ```
5. 点击 "Execute"
6. 看到 `201 Created` 表示成功

### 8. 完整测试流程

```powershell
# 运行测试脚本（需要 jq 工具）
# Windows 需要先安装 jq: choco install jq
bash test_api.sh
```

或者手动测试：

1. **注册** - `POST /api/v1/auth/register`
2. **登录** - `POST /api/v1/auth/login` → 获取 access_token
3. **查看用户信息** - `GET /api/v1/users/me` （带 Authorization: Bearer xxx）
4. **发送消息** - `POST /api/v1/chat/message` （需要配置 Dify API Key）

---

## 常见问题

### Q1: 端口被占用（Dify 占用 8000/8001）
**错误：** `OSError: [WinError 10048] 通常每个套接字地址只能使用一次`

**解决：**
```powershell
# 方法 1: 修改 .env 文件
# 编辑 BACKEND_PORT=8765 为其他值

# 方法 2: 命令行覆盖
uvicorn app.main:app --reload --host 0.0.0.0 --port 8888

# 推荐端口：8765, 8888, 9000, 8080
```

### Q2: 想用 PostgreSQL 而不是 SQLite？
**编辑 `.env` 文件：**

```ini
# 注释掉 SQLite
# DATABASE_URL=sqlite:///./dev.db

# 启用 PostgreSQL
DATABASE_URL=postgresql://postgres:你的密码@localhost:5432/ai_gateway_dev
```

**创建数据库：**
```powershell
psql -U postgres -c "CREATE DATABASE ai_gateway_dev;"
```

**详细说明见：** `CONFIG_GUIDE.md`

### Q3: 虚拟环境激活失败
**错误：** `无法加载文件，因为在此系统上禁止运行脚本`

**解决（PowerShell）：**
```powershell
# 临时允许执行脚本
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process

# 然后重新激活
venv\Scripts\activate
```

### Q4: pip 安装慢
**解决：** 使用国内镜像
```powershell
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

---

## 错误反馈

如果遇到错误，请：

1. **拍照** - 直接拍屏幕照片发给我
2. **或复制第一行错误** - 通常是关键信息
3. **告诉我你在哪一步** - 例如"在第 5 步初始化数据库时"

**不要手动修复代码** - 我会根据错误信息快速修复并更新 Git 仓库。

---

## 下一步

**明天上班验证时：**

1. **按上述步骤操作** - 5 分钟即可完成
2. **拍照反馈** - 任何错误直接拍照
3. **验证成功后告诉我** - 我立即开始前端开发

**验证成功后我会：**

1. ✅ 确认后端可用
2. 📱 开始生成前端 Vue 3 代码
3. 🎨 实现智谱清言风格的聊天界面

---

## Git 同步（后续更新）

当我更新代码后，你在 Windows 上拉取更新：

```powershell
cd ai-gateway
git pull origin master
```

如果有冲突或问题，告诉我。
