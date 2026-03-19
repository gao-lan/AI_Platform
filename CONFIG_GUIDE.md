# 配置修改指南

## 🎯 快速修改端口

### 方法 1：修改 .env 文件（推荐）

编辑 `backend/.env` 文件：

```ini
# 修改后端 API 端口（默认 8765）
BACKEND_PORT=8765

# 可以改为任何其他端口
BACKEND_PORT=9000
BACKEND_PORT=8888
BACKEND_PORT=8080
```

### 方法 2：命令行覆盖

启动时指定端口：

```bash
# Linux/Mac
BACKEND_PORT=9000 uvicorn app.main:app --reload

# Windows PowerShell
$env:BACKEND_PORT=9000; uvicorn app.main:app --reload

# Windows CMD
set BACKEND_PORT=9000 && uvicorn app.main:app --reload
```

### 方法 3：修改代码（不推荐）

编辑 `backend/app/core/config.py`：

```python
BACKEND_PORT: int = 8765  # 修改这里的默认值
```

---

## 🗄️ 切换数据库

### SQLite → PostgreSQL

**1. 编辑 `.env` 文件：**

```ini
# 注释掉 SQLite
# DATABASE_URL=sqlite:///./dev.db

# 启用 PostgreSQL
DATABASE_URL=postgresql://postgres:你的密码@localhost:5432/ai_gateway_dev
```

**2. 创建数据库：**

```bash
psql -U postgres -c "CREATE DATABASE ai_gateway_dev;"
```

**3. 初始化表：**

```bash
python init_db.py
```

**4. 启动服务：**

```bash
uvicorn app.main:app --reload
```

### PostgreSQL → SQLite

**编辑 `.env` 文件：**

```ini
# 注释掉 PostgreSQL
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_gateway_dev

# 启用 SQLite
DATABASE_URL=sqlite:///./dev.db
```

**启动即可，无需额外配置！**

---

## 🔧 常见端口冲突解决

### Dify 占用 8000/8001 端口

**推荐端口列表（不易冲突）：**

| 端口 | 说明 |
|------|------|
| 8765 | 默认推荐 |
| 8888 | 常用备选 |
| 9000 | 常用备选 |
| 8080 | 常见 HTTP 替代 |
| 8081 | 常见 HTTP 替代 |
| 3001 | Node.js 常用 |
| 4000 | 通用替代 |

**检查端口占用：**

```bash
# Linux/Mac
lsof -i :8000
netstat -tulpn | grep 8000

# Windows PowerShell
netstat -ano | findstr :8000
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess
```

**杀掉占用进程（谨慎使用）：**

```bash
# Linux
kill -9 <PID>

# Windows
taskkill /PID <PID> /F
```

---

## 📝 完整配置示例

### 开发环境（SQLite + 端口 8765）

```ini
# .env
APP_ENV=development
DEBUG=True

DATABASE_URL=sqlite:///./dev.db
BACKEND_PORT=8765

SECRET_KEY=dev-secret-key
JWT_SECRET_KEY=dev-jwt-secret-key

DIFY_API_KEY=your-dify-api-key
DIFY_API_URL=https://api.dify.ai/v1
```

### 开发环境（PostgreSQL + 端口 9000）

```ini
# .env
APP_ENV=development
DEBUG=True

DATABASE_URL=postgresql://postgres:password@localhost:5432/ai_gateway_dev
BACKEND_PORT=9000

SECRET_KEY=dev-secret-key
JWT_SECRET_KEY=dev-jwt-secret-key

DIFY_API_KEY=your-dify-api-key
```

### 生产环境（PostgreSQL + 端口 80）

```ini
# .env
APP_ENV=production
DEBUG=False

DATABASE_URL=postgresql://user:password@db-host:5432/ai_gateway_prod
BACKEND_PORT=80

SECRET_KEY=your-production-secret-key-change-me
JWT_SECRET_KEY=your-production-jwt-secret-key

DIFY_API_KEY=your-dify-api-key
```

---

## 🚀 快速验证（SQLite）

```bash
cd backend

# 1. 确保 .env 使用 SQLite
# DATABASE_URL=sqlite:///./dev.db

# 2. 安装依赖
pip install -r requirements.txt

# 3. 初始化数据库
python init_db.py

# 4. 启动服务（默认 8765 端口）
uvicorn app.main:app --reload

# 5. 访问
# http://localhost:8765
# http://localhost:8765/docs
```

---

## 📊 配置优先级

配置加载优先级（从高到低）：

1. **环境变量** - 命令行设置的环境变量
2. **.env 文件** - `backend/.env` 中的配置
3. **默认值** - `config.py` 中定义的默认值

**示例：**

```bash
# 即使 .env 中 BACKEND_PORT=8765
# 命令行设置会覆盖
BACKEND_PORT=9999 uvicorn app.main:app --reload
# 实际使用 9999 端口
```

---

## ❓ 常见问题

### Q: 修改端口后无法访问？
**A:** 检查防火墙设置，确保新端口允许访问

### Q: SQLite 和 PostgreSQL 性能差异？
**A:** 
- SQLite：适合开发验证，单文件，零配置
- PostgreSQL：适合生产，支持并发，功能完整

### Q: 可以动态切换数据库吗？
**A:** 可以！只需修改 `.env` 中的 `DATABASE_URL`，无需改代码

### Q: 端口被占用但不想用默认 8765？
**A:** 随机选一个 8000-9999 之间的端口，或运行 `python -m http.server 12345` 测试

---

## 🔐 安全提醒

**生产环境必须修改：**

```ini
SECRET_KEY=使用随机生成的长字符串
JWT_SECRET_KEY=使用随机生成的长字符串
DEBUG=False
```

**生成随机密钥：**

```python
# Python
import secrets
print(secrets.token_urlsafe(32))
```

```bash
# Linux/Mac
openssl rand -hex 32
```

---

记住：**所有配置都可以通过修改 `.env` 文件完成，无需改动代码！**
