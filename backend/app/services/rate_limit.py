"""
限流服务
核心并发控制逻辑，预留 Redis 扩展性
"""
from sqlalchemy.orm import Session, scoped_session
from sqlalchemy import select, update
from datetime import date, datetime
from typing import Tuple
import logging

from app.core.config import get_settings
from app.models.user import User
from app.models.rate_limit import RateLimit

logger = logging.getLogger(__name__)
settings = get_settings()


class RateLimitService:
    """
    限流服务
    
    并发控制策略：
    - 当前：PostgreSQL SELECT FOR UPDATE 行锁
    - 未来：Redis INCR 原子操作（通过接口抽象切换）
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_or_create_rate_limit(
        self,
        user_id: int,
        user: User
    ) -> RateLimit:
        """
        获取或创建当日的限流记录
        使用 FOR UPDATE 锁定防止并发超卖
        """
        today = date.today()
        
        # 获取用户配额（用户级覆盖或全局默认）
        token_limit = user.daily_token_limit or settings.DEFAULT_DAILY_TOKEN_LIMIT
        request_limit = user.daily_request_limit or settings.DEFAULT_DAILY_REQUEST_LIMIT
        
        # 使用 FOR UPDATE 锁定查询（并发安全）
        rate_limit = (
            self.db.query(RateLimit)
            .with_for_update()
            .filter(
                RateLimit.user_id == user_id,
                RateLimit.usage_date == today
            )
            .first()
        )
        
        if rate_limit is None:
            # 创建今日记录
            rate_limit = RateLimit(
                user_id=user_id,
                usage_date=today,
                token_count=0,
                request_count=0,
                token_limit=token_limit,
                request_limit=request_limit,
                is_blocked=False
            )
            self.db.add(rate_limit)
            self.db.commit()
            self.db.refresh(rate_limit)
        else:
            # 更新配额快照（如果用户配置变更）
            if rate_limit.token_limit != token_limit or rate_limit.request_limit != request_limit:
                rate_limit.token_limit = token_limit
                rate_limit.request_limit = request_limit
                self.db.commit()
        
        return rate_limit
    
    def check_and_consume(
        self,
        user_id: int,
        user: User,
        token_cost: int
    ) -> Tuple[bool, dict]:
        """
        检查并消耗配额
        
        返回：(是否成功，使用量信息)
        
        并发安全：使用事务 + 行锁确保原子性
        """
        rate_limit = self.get_or_create_rate_limit(user_id, user)
        
        # 检查是否已超额
        if rate_limit.is_exceeded():
            logger.warning(
                f"User {user_id} exceeded limit: "
                f"tokens={rate_limit.token_count}/{rate_limit.token_limit}, "
                f"requests={rate_limit.request_count}/{rate_limit.request_limit}"
            )
            return False, {
                "blocked": True,
                "token_remaining": 0,
                "request_remaining": 0,
                "token_limit": rate_limit.token_limit,
                "request_limit": rate_limit.request_limit,
            }
        
        # 检查本次消耗是否会超额
        if rate_limit.token_count + token_cost > rate_limit.token_limit:
            logger.warning(
                f"User {user_id} would exceed token limit: "
                f"{rate_limit.token_count} + {token_cost} > {rate_limit.token_limit}"
            )
            return False, {
                "blocked": False,
                "token_remaining": rate_limit.get_remaining_tokens(),
                "request_remaining": rate_limit.get_remaining_requests(),
                "token_limit": rate_limit.token_limit,
                "request_limit": rate_limit.request_limit,
                "error": "token_limit_exceeded"
            }
        
        if rate_limit.request_count + 1 > rate_limit.request_limit:
            logger.warning(
                f"User {user_id} would exceed request limit"
            )
            return False, {
                "blocked": False,
                "token_remaining": rate_limit.get_remaining_tokens(),
                "request_remaining": 0,
                "token_limit": rate_limit.token_limit,
                "request_limit": rate_limit.request_limit,
                "error": "request_limit_exceeded"
            }
        
        # 消耗配额
        rate_limit.token_count += token_cost
        rate_limit.request_count += 1
        
        # 检查是否刚超额
        if rate_limit.is_exceeded():
            rate_limit.is_blocked = True
            rate_limit.blocked_at = datetime.utcnow()
            logger.warning(f"User {user_id} has been blocked due to limit exceeded")
        
        self.db.commit()
        self.db.refresh(rate_limit)
        
        return True, {
            "blocked": False,
            "token_remaining": rate_limit.get_remaining_tokens(),
            "request_remaining": rate_limit.get_remaining_requests(),
            "token_limit": rate_limit.token_limit,
            "request_limit": rate_limit.request_limit,
        }
    
    def get_usage_stats(self, user_id: int, user: User) -> dict:
        """获取用户使用统计"""
        rate_limit = self.get_or_create_rate_limit(user_id, user)
        
        return {
            "today_tokens": rate_limit.token_count,
            "today_requests": rate_limit.request_count,
            "token_limit": rate_limit.token_limit,
            "request_limit": rate_limit.request_limit,
            "token_remaining": rate_limit.get_remaining_tokens(),
            "request_remaining": rate_limit.get_remaining_requests(),
            "is_blocked": rate_limit.is_blocked,
        }
    
    def reset_daily_limit(self, user_id: int):
        """重置用户当日限额（管理员操作）"""
        today = date.today()
        rate_limit = (
            self.db.query(RateLimit)
            .filter(
                RateLimit.user_id == user_id,
                RateLimit.usage_date == today
            )
            .first()
        )
        
        if rate_limit:
            rate_limit.token_count = 0
            rate_limit.request_count = 0
            rate_limit.is_blocked = False
            rate_limit.blocked_at = None
            self.db.commit()
            logger.info(f"Reset daily limit for user {user_id}")


# =============================================================================
# Redis 限流接口（预留扩展性）
# =============================================================================
# 未来实现 Redis 限流时，创建 RedisRateLimitService 实现相同接口
# 然后通过配置切换使用哪个服务
