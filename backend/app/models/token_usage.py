"""
Token 使用记录模型
用于统计和配额管理
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Date
from sqlalchemy.orm import relationship
from datetime import datetime, date

from app.core.database import Base


class TokenUsage(Base):
    """Token 使用记录表"""
    __tablename__ = "token_usages"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    
    # Token 统计
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    
    # 模型信息（用于按模型统计）
    model_id = Column(String(50), nullable=False)
    model_multiplier = Column(Float, default=1.0)  # 模型消耗倍数
    
    # 计算后的消耗（考虑倍数）
    adjusted_tokens = Column(Integer, default=0)  # total_tokens * multiplier
    
    # 日期（用于按天统计）
    usage_date = Column(Date, nullable=False, index=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关联关系
    user = relationship("User", back_populates="token_usages")
    
    def __repr__(self):
        return f"<TokenUsage(id={self.id}, user_id={self.user_id}, date={self.usage_date})>"
