# Windows 本地验证指南

## 快速开始（5 分钟）

### 1. 从 Workspace 拉取代码

```powershell
# 打开 PowerShell 或 Git Bash
cd C:\Users\你的用户名\Projects  # 或你常用的代码目录

# 从 workspace 拉取代码
git clone /mnt/c/admin/openclaw/workspace/ai-gateway
# 或者如果是 WSL 路径
# git clone //wsl$/Ubuntu/home/admin/openclaw/workspace/ai-gateway

# 如果上面的路径不行，直接从 workspace 复制整个文件夹
# 复制 ai-gateway 文件夹到你的 Windows 目录
```

**如果 Git 路径不通**，直接复制文件夹：
```
从：/home/admin/openclaw/workspace/ai-gateway
到：C:\Users\你的用户名\Projects\ai-gateway
```

### 2. 配置数据库

```powershell
cd ai-gateway\backend

# 复制配置文件
copy .env.example .env

# 用记事本或 VS Code 编辑 .env 文件
notepad .env
```

**修改以下配置：**

```ini
# 数据库连接（根据你的 PostgreSQL 配置修改）
DATABASE_URL=postgresql://postgres:你的密码@localhost:5432/ai_gateway_dev

# Dify API 密钥（如果没有，暂时留空，后面会提示错误）
DIFY_API_KEY=你的-dify-api-key

# 密钥（生产环境必须修改，开发环境可以保留）
SECRET_KEY=dev-secret-key-change-in-production
JWT_SECRET_KEY=dev-jwt-secret-key
```

### 3. 创建数据库

```powershell
# 方法 1: 使用 psql 命令行
psql -U postgres -c "CREATE DATABASE ai_gateway_dev;"

# 方法 2: 使用 pgAdmin
# 右键 Databases → Create → Database
# 名称：ai_gateway_dev
```

### 4. 安装依赖

```powershell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 5. 初始化数据库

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

### 6. 启动服务

```powershell
# 开发模式（自动重载）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

看到以下输出表示成功：
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### 7. 验证服务

**浏览器访问：**
- http://localhost:8000 - 根页面
- http://localhost:8000/docs - API 文档（Swagger UI）
- http://localhost:8000/health - 健康检查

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

### Q1: 端口 8000 被占用
**错误：** `OSError: [WinError 10048] 通常每个套接字地址只能使用一次`

**解决：**
```powershell
# 使用其他端口
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

### Q2: PostgreSQL 连接失败
**错误：** `psycopg2.OperationalError: could not connect to server`

**检查：**
1. PostgreSQL 服务是否运行
2. 用户名密码是否正确
3. 防火墙是否阻止 5432 端口

**解决：**
```powershell
# 检查 PostgreSQL 服务
Get-Service -Name postgresql*

# 启动服务
Start-Service postgresql-x64-14  # 版本号可能不同
```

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

验证成功后告诉我，我会：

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
