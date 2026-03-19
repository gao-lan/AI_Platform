# Provider 切换指南

## 🎯 快速切换

### 当前支持

| Provider | 状态 | 说明 |
|---------|------|------|
| **Dify** | ✅ 生产就绪 | 默认 Provider |
| **Mock** | ✅ 测试就绪 | 无需 API Key，用于测试 |
| **LangChain** | 📋 模板就绪 | 需实现代码（见下方） |
| **Agno** | 📋 模板就绪 | 需实现代码（见下方） |

---

## 🔄 切换步骤

### 方法 1：修改 .env 文件（推荐）

**1. 编辑 `backend/.env`：**

```ini
# 切换到 Dify
LLM_PROVIDER=dify

# 切换到 Mock（测试用）
LLM_PROVIDER=mock

# 切换到 LangChain（需先实现）
LLM_PROVIDER=langchain

# 切换到 Agno（需先实现）
LLM_PROVIDER=agno
```

**2. 重启服务：**

```bash
uvicorn app.main:app --reload
```

---

### 方法 2：环境变量覆盖

```bash
# 临时切换
LLM_PROVIDER=mock uvicorn app.main:app --reload

# Windows PowerShell
$env:LLM_PROVIDER="mock"; uvicorn app.main:app --reload
```

---

## 📦 安装依赖

### LangChain

```bash
pip install langchain langchain-openai langchain-anthropic
```

**可选工具：**
```bash
pip install langchain-community langchainhub
```

### Agno

```bash
pip install agno
```

---

## 🔧 实现新 Provider

### LangChain Provider 实现

**1. 创建文件：** `backend/app/services/langchain_provider.py`

```python
"""
LangChain Deep Agents Provider
参考：https://docs.langchain.com/oss/python/langchain/deepagents
"""
import uuid
from typing import AsyncGenerator, Dict, Any, List, Optional

from app.services.llm_provider import LLMProvider


class LangChainProvider(LLMProvider):
    """LangChain Provider 实现"""
    
    def __init__(self, model_id: str = "gpt-4o"):
        from langchain.agents import create_agent
        from langchain_openai import ChatOpenAI
        
        self.model_id = model_id
        self.model = ChatOpenAI(model=model_id)
        
        # 创建 Agent
        self.agent = create_agent(
            model=self.model,
            tools=[],  # 添加自定义工具
            system_prompt="You are a helpful assistant.",
        )
    
    @property
    def provider_name(self) -> str:
        return "LangChain"
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """非流式聊天"""
        # 构建消息历史（如果有会话）
        messages = [{"role": "user", "content": message}]
        
        # 调用 Agent
        response = await self.agent.ainvoke({
            "messages": messages
        })
        
        # 提取回复
        assistant_message = response["messages"][-1]
        
        return {
            "message_id": str(uuid.uuid4()),
            "content": assistant_message.content,
            "conversation_id": conversation_id,
            "model_id": model_id or self.model_id,
            "usage": response.get("usage_metadata", {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0
            }),
            "metadata": {}
        }
    
    async def chat_stream(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天"""
        import json
        
        try:
            # 流式调用
            async for chunk in self.agent.astream({
                "messages": [{"role": "user", "content": message}]
            }):
                # 提取内容
                content = chunk.get("messages", [])[-1].content
                if content:
                    yield f"data: {json.dumps({'type': 'content', 'data': content})}\n\n"
            
            # 完成信号
            yield f"data: {json.dumps({
                'type': 'done',
                'conversation_id': conversation_id,
                'message_id': str(uuid.uuid4())
            })}\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
    
    async def get_history(
        self,
        conversation_id: str,
        limit: int = 20,
        **kwargs
    ) -> Dict[str, Any]:
        """
        获取会话历史
        
        注意：LangChain 不内置会话管理，需要自己实现
        这里返回空列表，实际应从数据库读取
        """
        return {"messages": [], "total": 0}
    
    async def get_models(self) -> List[Dict[str, Any]]:
        """获取支持的模型"""
        return [
            {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai"},
            {"id": "claude-sonnet-4-6", "name": "Claude Sonnet 4", "provider": "anthropic"},
            {"id": "claude-3-5-sonnet", "name": "Claude 3.5 Sonnet", "provider": "anthropic"},
        ]
```

**2. 修改 `backend/app/services/llm_provider.py`：**

```python
# 在 get_llm_provider() 函数中
elif provider_type == ProviderType.LANGCHAIN:
    from app.services.langchain_provider import LangChainProvider
    return LangChainProvider()
```

**3. 配置环境变量：**

```ini
LLM_PROVIDER=langchain
OPENAI_API_KEY=sk-xxx  # 或 ANTHROPIC_API_KEY
```

---

### Agno Provider 实现

**1. 创建文件：** `backend/app/services/agno_provider.py`

```python
"""
Agno Provider
参考：https://docs.agno.com/agents/overview
"""
import uuid
from typing import AsyncGenerator, Dict, Any, List, Optional

from app.services.llm_provider import LLMProvider


class AgnoProvider(LLMProvider):
    """Agno Provider 实现"""
    
    def __init__(self, model_id: str = "gpt-4o"):
        from agno.agent import Agent
        from agno.models.openai import OpenAIChat
        
        self.model_id = model_id
        self.agent = Agent(
            model=OpenAIChat(id=model_id),
            tools=[],  # 添加自定义工具
        )
    
    @property
    def provider_name(self) -> str:
        return "Agno"
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """非流式聊天"""
        response = self.agent.run(message)
        
        return {
            "message_id": str(uuid.uuid4()),
            "content": response.content,
            "conversation_id": conversation_id,
            "model_id": model_id or self.model_id,
            "usage": response.usage,
            "metadata": {}
        }
    
    async def chat_stream(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天"""
        import json
        
        try:
            # 流式运行
            for chunk in self.agent.run(message, stream=True):
                if chunk.content:
                    yield f"data: {json.dumps({'type': 'content', 'data': chunk.content})}\n\n"
            
            # 完成信号
            yield f"data: {json.dumps({
                'type': 'done',
                'conversation_id': conversation_id,
                'message_id': str(uuid.uuid4())
            })}\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
    
    async def get_history(
        self,
        conversation_id: str,
        limit: int = 20,
        **kwargs
    ) -> Dict[str, Any]:
        return {"messages": [], "total": 0}
    
    async def get_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai"},
        ]
```

**2. 修改 `backend/app/services/llm_provider.py`：**

```python
elif provider_type == ProviderType.AGNO:
    from app.services.agno_provider import AgnoProvider
    return AgnoProvider()
```

---

## ✅ 验证切换

### 测试 API

```bash
# 1. 健康检查
curl http://localhost:8765/health

# 2. 发送测试消息
curl -X POST http://localhost:8765/api/v1/chat/message \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "content": "你好",
    "model_id": "gpt-4o"
  }'
```

### 查看日志

```bash
# 查看使用的 Provider
tail -f logs/app.log | grep "Provider"
```

---

## 🎛️ 高级用法

### 多 Provider 路由（未来）

根据规则自动选择 Provider：

```python
class ProviderRouter:
    def get_provider(self, user_id: str, model_id: str) -> LLMProvider:
        # VIP 用户用 GPT-4
        if is_vip_user(user_id):
            return LangChainProvider(model_id="gpt-4o")
        
        # 普通用户用 Dify
        return DifyProvider()
```

### 故障转移

```python
async def chat_with_fallback(message: str):
    providers = [LangChainProvider(), DifyProvider(), MockProvider()]
    
    for provider in providers:
        try:
            return await provider.chat(message)
        except Exception as e:
            logger.warning(f"{provider.provider_name} failed: {e}")
            continue
    
    raise Exception("All providers failed")
```

---

## 📊 对比测试

### 响应时间

```bash
# 测试 Dify
time curl -X POST http://localhost:8765/api/v1/chat/message \
  -H "Authorization: Bearer TOKEN" \
  -d '{"content": "test", "model_id": "dify"}'

# 测试 LangChain
LLM_PROVIDER=langchain uvicorn app.main:app --reload
time curl -X POST http://localhost:8765/api/v1/chat/message \
  -H "Authorization: Bearer TOKEN" \
  -d '{"content": "test", "model_id": "gpt-4o"}'
```

### 成本对比

| Provider | 成本 | 延迟 | 质量 |
|---------|------|------|------|
| Dify | 中 | 中 | 中 |
| LangChain (GPT-4) | 高 | 中 | 高 |
| LangChain (GPT-4o-mini) | 低 | 低 | 中 |
| Agno | 取决于模型 | 取决于模型 | 取决于模型 |
| Mock | 免费 | 极低 | 测试用 |

---

## 🔐 安全提醒

**生产环境切换时：**

1. **API Key 管理** - 使用环境变量或密钥管理服务
2. **速率限制** - 不同 Provider 可能有不同限制
3. **成本监控** - 设置预算告警
4. **日志审计** - 记录所有 API 调用

---

## 📚 参考资源

- **LangChain Deep Agents**: https://docs.langchain.com/oss/python/langchain/deepagents
- **Agno Agents**: https://docs.agno.com/agents/overview
- **Dify API**: https://docs.dify.ai/api-reference

---

**记住：通过抽象层，业务代码无需修改即可切换 Provider！**
