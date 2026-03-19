"""
Pydantic Schemas - 聊天和会话相关
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# =============================================================================
# 请求 Schema
# =============================================================================

class ChatMessage(BaseModel):
    """单条聊天消息"""
    content: str = Field(..., min_length=1)
    model_id: str = Field(..., description="使用的模型 ID")


class ChatStreamRequest(BaseModel):
    """流式聊天请求"""
    conversation_id: Optional[int] = None  # None 表示创建新会话
    message: str = Field(..., min_length=1)
    model_id: str = Field(..., description="使用的模型 ID")


# =============================================================================
# 响应 Schema
# =============================================================================

class MessageResponse(BaseModel):
    """消息响应"""
    id: int
    role: str
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """会话响应"""
    id: int
    title: Optional[str]
    model_id: str
    model_name: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime]
    message_count: int = 0
    
    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    """会话列表响应"""
    conversations: List[ConversationResponse]
    total: int


class ChatResponse(BaseModel):
    """聊天响应（非流式）"""
    conversation_id: int
    message_id: int
    content: str
    model_id: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    usage_stats: dict  # 当前使用量统计


class StreamChunk(BaseModel):
    """流式响应块"""
    type: str  # content | done | error
    data: str | dict
    conversation_id: Optional[int] = None
    message_id: Optional[int] = None
