"""
会话和消息模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base


class Conversation(Base):
    """会话表（一次完整的对话）"""
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=True)  # 会话标题（可自动生成）
    
    # 模型信息
    model_id = Column(String(50), nullable=False)  # 使用的模型 ID
    model_name = Column(String(100), nullable=True)  # 模型显示名称
    
    # 状态
    is_active = Column(Boolean, default=True)  # 是否正在使用中
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_message_at = Column(DateTime, nullable=True)
    
    # 关联关系
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, title={self.title})>"


class Message(Base):
    """消息表（会话中的单条消息）"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    
    # 消息内容
    role = Column(String(20), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    
    # Token 统计
    prompt_tokens = Column(Integer, default=0)  # 输入 token 数
    completion_tokens = Column(Integer, default=0)  # 输出 token 数
    total_tokens = Column(Integer, default=0)  # 总 token 数
    
    # Dify API 响应元数据
    message_id = Column(String(100), nullable=True)  # Dify 返回的消息 ID
    parent_message_id = Column(String(100), nullable=True)  # 父消息 ID（用于多轮对话）
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关联关系
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, role={self.role})>"
