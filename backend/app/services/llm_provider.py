"""
LLM Provider 抽象层
封装 Dify/LangChain/Agno 等 Provider，支持无缝切换

设计原则：
1. 统一接口 - 所有 Provider 实现相同接口
2. 配置驱动 - 通过环境变量切换 Provider
3. 依赖倒置 - 业务代码依赖抽象，不依赖具体实现
4. 渐进迁移 - 支持同时运行多个 Provider，逐步迁移

参考：
- LangChain Deep Agents: https://docs.langchain.com/oss/python/langchain/deepagents
- Agno: https://docs.agno.com
"""
import httpx
import logging
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ProviderType(str, Enum):
    """支持的 Provider 类型"""
    DIFY = "dify"
    LANGCHAIN = "langchain"
    AGNO = "agno"
    MOCK = "mock"  # 用于测试


class LLMProvider(ABC):
    """
    LLM Provider 抽象基类
    
    所有 Provider 必须实现此接口
    
    设计参考：
    - LangChain: https://docs.langchain.com/oss/python/langchain/models
    - Agno: https://docs.agno.com/agents/overview
    """
    
    @abstractmethod
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        非流式聊天
        
        参数：
            message: 用户消息
            conversation_id: 会话 ID（用于多轮对话）
            model_id: 模型 ID（用于多模型切换）
            user_id: 用户 ID（用于统计）
            **kwargs: 扩展参数（不同 Provider 可能需要不同参数）
        
        返回：
            {
                "message_id": str,          # 消息 ID
                "content": str,             # 回复内容
                "conversation_id": str,     # 会话 ID
                "model_id": str,            # 使用的模型
                "usage": {                  # Token 使用统计
                    "prompt_tokens": int,
                    "completion_tokens": int,
                    "total_tokens": int
                },
                "metadata": {}              # 其他元数据
            }
        """
        pass
    
    @abstractmethod
    async def chat_stream(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        流式聊天（SSE 格式）
        
        生成：
            data: {"type": "content", "data": "回复内容片段"}
            data: {"type": "done", "conversation_id": "...", "message_id": "..."}
            data: {"type": "error", "data": "错误信息"}
        """
        pass
    
    @abstractmethod
    async def get_history(
        self,
        conversation_id: str,
        limit: int = 20,
        **kwargs
    ) -> Dict[str, Any]:
        """
        获取会话历史消息
        
        返回：
            {
                "messages": [
                    {"role": "user", "content": "..."},
                    {"role": "assistant", "content": "..."}
                ],
                "total": int
            }
        """
        pass
    
    @abstractmethod
    async def get_models(self) -> List[Dict[str, Any]]:
        """
        获取支持的模型列表
        
        返回：
            [
                {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
                {"id": "claude-sonnet-4", "name": "Claude Sonnet 4", "provider": "anthropic"}
            ]
        """
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Provider 名称"""
        pass


class DifyProvider(LLMProvider):
    """
    Dify API Provider 实现
    
    API 文档：https://docs.dify.ai/api-reference
    """
    
    def __init__(self):
        self.base_url = settings.DIFY_API_URL.rstrip("/")
        self.api_key = settings.DIFY_API_KEY
        self.timeout = 60.0
    
    @property
    def provider_name(self) -> str:
        return "Dify"
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Dify 非流式聊天"""
        url = f"{self.base_url}/chat-messages"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": kwargs.get("inputs", {}),
            "query": message,
            "response_mode": "blocking",
            "user": f"user_{user_id}" if user_id else "anonymous",
            "conversation_id": conversation_id,
        }
        
        # 移除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                
                return {
                    "message_id": data.get("message_id"),
                    "content": data.get("answer", ""),
                    "conversation_id": data.get("conversation_id"),
                    "model_id": model_id or "dify-default",
                    "usage": data.get("usage", {
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "total_tokens": 0
                    }),
                    "metadata": {
                        "finish_reason": data.get("finish_reason"),
                        "retriever_resources": data.get("retriever_resources", []),
                    }
                }
            except httpx.HTTPStatusError as e:
                logger.error(f"Dify API HTTP error: {e.response.status_code} - {e.response.text}")
                raise Exception(f"Dify API request failed: {e.response.status_code}")
            except httpx.RequestError as e:
                logger.error(f"Dify API request error: {e}")
                raise Exception(f"Dify API connection error: {str(e)}")
    
    async def chat_stream(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Dify 流式聊天（SSE）"""
        import json
        
        url = f"{self.base_url}/chat-messages"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": kwargs.get("inputs", {}),
            "query": message,
            "response_mode": "streaming",
            "user": f"user_{user_id}" if user_id else "anonymous",
            "conversation_id": conversation_id,
        }
        
        payload = {k: v for k, v in payload.items() if v is not None}
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    response.raise_for_status()
                    
                    async for line in response.aiter_lines():
                        if line.startswith("data:"):
                            data = line[5:].strip()
                            if data:
                                yield f"data: {data}\n\n"
            except httpx.HTTPStatusError as e:
                error_data = json.dumps({
                    "type": "error",
                    "data": f"Dify API error: {e.response.status_code}"
                })
                yield f"data: {error_data}\n\n"
            except httpx.RequestError as e:
                error_data = json.dumps({
                    "type": "error",
                    "data": f"Dify API connection error: {str(e)}"
                })
                yield f"data: {error_data}\n\n"
    
    async def get_history(
        self,
        conversation_id: str,
        limit: int = 20,
        **kwargs
    ) -> Dict[str, Any]:
        """获取 Dify 会话历史"""
        url = f"{self.base_url}/messages"
        
        params = {
            "conversation_id": conversation_id,
            "limit": limit,
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
                return {
                    "messages": data.get("data", []),
                    "total": data.get("total", 0),
                }
            except httpx.HTTPError as e:
                logger.error(f"Dify API error: {e}")
                raise Exception(f"Dify API request failed: {str(e)}")
    
    async def get_models(self) -> List[Dict[str, Any]]:
        """获取 Dify 支持的模型"""
        # Dify 的模型由应用配置决定，这里返回配置的模型列表
        return settings.supported_models_list


class MockProvider(LLMProvider):
    """
    Mock Provider（用于测试，无需 API Key）
    """
    
    @property
    def provider_name(self) -> str:
        return "Mock"
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        return {
            "message_id": "mock-msg-123",
            "content": f"[Mock] 收到你的消息：{message}",
            "conversation_id": conversation_id or "mock-conv-123",
            "model_id": model_id or "mock-model",
            "usage": {
                "prompt_tokens": len(message),
                "completion_tokens": 50,
                "total_tokens": len(message) + 50
            },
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
        import json
        
        yield f"data: {json.dumps({'type': 'content', 'data': '[Mock] '})}\n\n"
        yield f"data: {json.dumps({'type': 'content', 'data': message})}\n\n"
        yield f"data: {json.dumps({
            'type': 'done',
            'conversation_id': conversation_id or 'mock-conv-123',
            'message_id': 'mock-msg-123'
        })}\n\n"
    
    async def get_history(
        self,
        conversation_id: str,
        limit: int = 20,
        **kwargs
    ) -> Dict[str, Any]:
        return {"messages": [], "total": 0}
    
    async def get_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": "mock-model", "name": "Mock Model", "provider": "mock"},
        ]


# =============================================================================
# 未来 Provider 实现模板
# =============================================================================
# 
# class LangChainProvider(LLMProvider):
#     """
#     LangChain Deep Agents Provider
#     
#     参考：https://docs.langchain.com/oss/python/langchain/deepagents
#     """
#     
#     def __init__(self):
#         from langchain.agents import create_agent
#         from langchain_openai import ChatOpenAI
#         
#         self.model = ChatOpenAI(model="gpt-4o")
#         self.agent = create_agent(
#             model=self.model,
#             tools=[],  # 自定义工具
#         )
#     
#     @property
#     def provider_name(self) -> str:
#         return "LangChain"
#     
#     async def chat(self, message: str, **kwargs) -> Dict[str, Any]:
#         response = await self.agent.ainvoke({
#             "messages": [{"role": "user", "content": message}]
#         })
#         return {
#             "message_id": str(uuid.uuid4()),
#             "content": response["messages"][-1].content,
#             "conversation_id": kwargs.get("conversation_id"),
#             "model_id": "gpt-4o",
#             "usage": response.get("usage_metadata", {}),
#         }
#     
#     async def chat_stream(self, message: str, **kwargs) -> AsyncGenerator[str, None]:
#         # 实现流式输出
#         pass
#     
#     async def get_history(self, conversation_id: str, **kwargs) -> Dict[str, Any]:
#         # LangChain 不内置会话管理，需要自己实现
#         return {"messages": [], "total": 0}
#     
#     async def get_models(self) -> List[Dict[str, Any]]:
#         return [
#             {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
#             {"id": "claude-sonnet-4", "name": "Claude Sonnet 4", "provider": "anthropic"},
#         ]
# 
# 
# class AgnoProvider(LLMProvider):
#     """
#     Agno Provider
#     
#     参考：https://docs.agno.com/agents/overview
#     """
#     
#     def __init__(self):
#         from agno.agent import Agent
#         from agno.models.openai import OpenAIChat
#         
#         self.agent = Agent(
#             model=OpenAIChat(id="gpt-4o"),
#             tools=[],
#         )
#     
#     @property
#     def provider_name(self) -> str:
#         return "Agno"
#     
#     async def chat(self, message: str, **kwargs) -> Dict[str, Any]:
#         response = self.agent.run(message)
#         return {
#             "message_id": str(uuid.uuid4()),
#             "content": response.content,
#             "conversation_id": kwargs.get("conversation_id"),
#             "model_id": "gpt-4o",
#             "usage": response.usage,
#         }
#     
#     async def chat_stream(self, message: str, **kwargs) -> AsyncGenerator[str, None]:
#         # 实现流式输出
#         pass
#     
#     async def get_history(self, conversation_id: str, **kwargs) -> Dict[str, Any]:
#         return {"messages": [], "total": 0}
#     
#     async def get_models(self) -> List[Dict[str, Any]]:
#         return [
#             {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
#         ]


# =============================================================================
# Provider 工厂
# =============================================================================

def get_llm_provider(provider_type: Optional[ProviderType] = None) -> LLMProvider:
    """
    获取 LLM Provider 实例
    
    通过配置或参数指定 Provider 类型
    
    参数：
        provider_type: 指定 Provider 类型，None 则使用配置
    
    返回：
        LLMProvider 实例
    
    示例：
        # 使用配置
        provider = get_llm_provider()
        
        # 指定 Provider
        provider = get_llm_provider(ProviderType.LANGCHAIN)
        provider = get_llm_provider(ProviderType.MOCK)  # 测试用
    """
    
    # 确定 Provider 类型
    if provider_type is None:
        # 从配置读取
        provider_str = getattr(settings, 'LLM_PROVIDER', 'dify').lower()
        try:
            provider_type = ProviderType(provider_str)
        except ValueError:
            logger.warning(f"Unknown provider '{provider_str}', using Dify")
            provider_type = ProviderType.DIFY
    
    # 创建 Provider 实例
    if provider_type == ProviderType.DIFY:
        return DifyProvider()
    elif provider_type == ProviderType.LANGCHAIN:
        # 需要安装：pip install langchain langchain-openai
        # from app.services.langchain_provider import LangChainProvider
        # return LangChainProvider()
        logger.warning("LangChain provider not implemented yet, using Mock")
        return MockProvider()
    elif provider_type == ProviderType.AGNO:
        # 需要安装：pip install agno
        # from app.services.agno_provider import AgnoProvider
        # return AgnoProvider()
        logger.warning("Agno provider not implemented yet, using Mock")
        return MockProvider()
    elif provider_type == ProviderType.MOCK:
        return MockProvider()
    else:
        logger.error(f"Unknown provider type: {provider_type}")
        return MockProvider()


# =============================================================================
# 多 Provider 路由（未来扩展）
# =============================================================================
# 
# class ProviderRouter:
#     """
#     多 Provider 路由器
#     
#     根据规则路由到不同 Provider：
#     - 按模型 ID 路由
#     - 按用户类型路由（VIP 用 GPT-4，普通用 Dify）
#     - 按成本路由（便宜优先）
#     - 按可用性路由（故障转移）
#     """
#     
#     def __init__(self):
#         self.providers = {
#             ProviderType.DIFY: DifyProvider(),
#             ProviderType.LANGCHAIN: LangChainProvider(),
#             ProviderType.AGNO: AgnoProvider(),
#         }
#     
#     def get_provider(self, user_id: str, model_id: str) -> LLMProvider:
#         """根据用户和模型选择 Provider"""
#         # 实现路由逻辑
#         pass
