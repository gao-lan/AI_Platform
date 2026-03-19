# 明天上班快速验证清单

## ✅ 5 分钟验证流程

### 步骤 1: 获取代码 (1 分钟)
```powershell
# 从 workspace 复制 ai-gateway 文件夹到
# C:\Users\你的用户名\Projects\ai-gateway

cd ai-gateway\backend
```

### 步骤 2: 配置 (1 分钟)
```powershell
# 复制配置文件
copy .env.example .env

# 用记事本打开
notepad .env

# 确认以下配置（默认已优化）：
# DATABASE_URL=sqlite:///./dev.db     ← SQLite 零配置
# BACKEND_PORT=8765                   ← 避免与 Dify 冲突
# DIFY_API_KEY=你的密钥                ← 可选，先留空
```

### 步骤 3: 安装依赖 (2 分钟)
```powershell
# 创建虚拟环境
python -m venv venv

# 激活
venv\Scripts\activate

# 安装
pip install -r requirements.txt
```

### 步骤 4: 初始化 (30 秒)
```powershell
python init_db.py
```

### 步骤 5: 启动 (30 秒)
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8765
```

### 步骤 6: 验证 (30 秒)
浏览器访问：
- http://localhost:8765/docs
- 点击 "Try it out" 测试注册 API

---

## 📸 错误反馈

**遇到任何问题，直接拍照！**

拍照要点：
- 确保错误信息清晰
- 告诉我在哪一步（如"步骤 3 安装依赖"）
- 我会快速修复并更新 Git

---

## 🎯 预期结果

```
✅ 数据库表创建成功
✅ Uvicorn running on http://0.0.0.0:8765
✅ API 文档可访问
```

---

## 📋 详细文档

- `WINDOWS_SETUP.md` - 完整 Windows 指南
- `CONFIG_GUIDE.md` - 配置修改指南
- `README.md` - 项目文档

---

**验证成功后告诉我，我立即开始前端开发！** 🚀
