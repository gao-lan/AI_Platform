"""
限流记录模型
用于跟踪用户每日使用量，支持并发安全的配额检查
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Date, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, date

from app.core.database import Base


class RateLimit(Base):
    """
    限流记录表
    按用户 + 日期 记录使用量
    
    并发控制策略：
    - 使用 SELECT FOR UPDATE 锁定记录防止超卖
    - 后期可切换到 Redis INCR 原子操作
    """
    __tablename__ = "rate_limits"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 日期分区（每天一条记录）
    usage_date = Column(Date, nullable=False, index=True)
    
    # 使用量统计
    token_count = Column(Integer, default=0)  # 已用 token 数
    request_count = Column(Integer, default=0)  # 已用请求次数
    
    # 配额限制（快照，避免用户配置变更影响历史）
    token_limit = Column(Integer, nullable=False)  # 当日 token 限额
    request_limit = Column(Integer, nullable=False)  # 当日请求限额
    
    # 状态
    is_blocked = Column(Boolean, default=False)  # 是否已超额封锁
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    blocked_at = Column(DateTime, nullable=True)  # 封锁时间
    
    # 关联关系
    user = relationship("User", back_populates="rate_limits")
    
    def __repr__(self):
        return f"<RateLimit(user_id={self.user_id}, date={self.usage_date})>"
    
    def is_exceeded(self) -> bool:
        """检查是否已超额"""
        return (self.token_count >= self.token_limit or 
                self.request_count >= self.request_limit or
                self.is_blocked)
    
    def get_remaining_tokens(self) -> int:
        """获取剩余 token 数"""
        return max(0, self.token_limit - self.token_count)
    
    def get_remaining_requests(self) -> int:
        """获取剩余请求次数"""
        return max(0, self.request_limit - self.request_count)
