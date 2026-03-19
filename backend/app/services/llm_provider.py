"""
Dify API 服务
封装 Dify API 调用，预留 LangChain 迁移路径
"""
import httpx
import logging
from typing import AsyncGenerator, Optional, Dict, Any
from datetime import datetime

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class DifyAPIService:
    """
    Dify API 服务
    
    设计原则：
    - 封装所有 Dify API 调用
    - 统一错误处理
    - 预留 LangChain 迁移接口（通过抽象基类）
    """
    
    def __init__(self):
        self.base_url = settings.DIFY_API_URL
        self.api_key = settings.DIFY_API_KEY
        self.timeout = 60.0  # 秒
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        非流式聊天
        
        返回：{
            "message_id": str,
            "content": str,
            "conversation_id": str,
            "usage": {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
        }
        """
        url = f"{self.base_url}/chat-messages"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": {},
            "query": message,
            "response_mode": "blocking",
            "user": f"user_{user_id}" if user_id else "anonymous",
        }
        
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                
                return {
                    "message_id": data.get("message_id"),
                    "content": data.get("answer", ""),
                    "conversation_id": data.get("conversation_id"),
                    "usage": data.get("usage", {
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "total_tokens": 0
                    }),
                }
            except httpx.HTTPError as e:
                logger.error(f"Dify API error: {e}")
                raise Exception(f"Dify API request failed: {str(e)}")
    
    async def chat_stream(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式聊天
        
        生成：SSE 格式的数据块
        """
        url = f"{self.base_url}/chat-messages"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": {},
            "query": message,
            "response_mode": "streaming",
            "user": f"user_{user_id}" if user_id else "anonymous",
        }
        
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    response.raise_for_status()
                    
                    async for line in response.aiter_lines():
                        if line.startswith("data:"):
                            # 解析 SSE 数据
                            data = line[5:].strip()
                            if data:
                                yield data
            except httpx.HTTPError as e:
                logger.error(f"Dify API stream error: {e}")
                raise Exception(f"Dify API stream request failed: {str(e)}")
    
    async def get_conversation_messages(
        self,
        conversation_id: str,
        limit: int = 20
    ) -> Dict[str, Any]:
        """获取会话历史消息"""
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
                return response.json()
            except httpx.HTTPError as e:
                logger.error(f"Dify API error: {e}")
                raise Exception(f"Dify API request failed: {str(e)}")


# =============================================================================
# Provider 抽象接口（预留 LangChain 迁移）
# =============================================================================

class LLMProvider:
    """
    LLM Provider 抽象基类
    
    未来迁移 LangChain 时：
    1. 创建 LangChainProvider 实现此接口
    2. 通过配置切换 provider
    3. 业务代码无需修改
    """
    
    async def chat(self, message: str, **kwargs) -> Dict[str, Any]:
        """非流式聊天"""
        raise NotImplementedError
    
    async def chat_stream(self, message: str, **kwargs) -> AsyncGenerator[str, None]:
        """流式聊天"""
        raise NotImplementedError
    
    async def get_history(self, conversation_id: str, **kwargs) -> Dict[str, Any]:
        """获取历史消息"""
        raise NotImplementedError


class DifyProvider(LLMProvider):
    """Dify Provider 实现"""
    
    def __init__(self):
        self.service = DifyAPIService()
    
    async def chat(self, message: str, **kwargs) -> Dict[str, Any]:
        return await self.service.chat(
            message=message,
            conversation_id=kwargs.get("conversation_id"),
            model_id=kwargs.get("model_id"),
            user_id=kwargs.get("user_id")
        )
    
    async def chat_stream(self, message: str, **kwargs) -> AsyncGenerator[str, None]:
        async for chunk in self.service.chat_stream(
            message=message,
            conversation_id=kwargs.get("conversation_id"),
            model_id=kwargs.get("model_id"),
            user_id=kwargs.get("user_id")
        ):
            yield chunk
    
    async def get_history(self, conversation_id: str, **kwargs) -> Dict[str, Any]:
        return await self.service.get_conversation_messages(
            conversation_id=conversation_id,
            limit=kwargs.get("limit", 20)
        )


# 工厂函数（通过配置切换 provider）
def get_llm_provider() -> LLMProvider:
    """获取 LLM Provider 实例"""
    # 当前固定使用 Dify
    # 未来可通过配置切换：settings.LLM_PROVIDER = "dify" | "langchain"
    return DifyProvider()
