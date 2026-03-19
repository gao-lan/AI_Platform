"""
管理 API
管理员功能：用户管理、配额调整、使用统计
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import date, timedelta
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.models.user import User
from app.models.rate_limit import RateLimit
from app.models.token_usage import TokenUsage
from app.schemas.user import UserResponse, UserUsageStats

router = APIRouter()


@router.get("/users", response_model=List[UserResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """获取用户列表（管理员）"""
    query = db.query(User)
    
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    users = query.offset(skip).limit(limit).all()
    return users


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """获取用户详情（管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.put("/users/{user_id}/quota")
def update_user_quota(
    user_id: int,
    daily_token_limit: Optional[int] = None,
    daily_request_limit: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """更新用户配额（管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if daily_token_limit is not None:
        user.daily_token_limit = daily_token_limit
    
    if daily_request_limit is not None:
        user.daily_request_limit = daily_request_limit
    
    db.commit()
    db.refresh(user)
    
    return {"message": "Quota updated", "user": user}


@router.post("/users/{user_id}/reset-daily")
def reset_user_daily_limit(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """重置用户当日限额（管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    rate_limit_service = RateLimitService(db)
    rate_limit_service.reset_daily_limit(user_id)
    
    return {"message": "Daily limit reset"}


@router.get("/stats/overview")
def get_stats_overview(
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """获取使用统计概览（管理员）"""
    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)
    
    # 总用户数
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    
    # 总 token 使用量
    total_usage = db.query(
        func.sum(TokenUsage.total_tokens).label("total_tokens")
    ).filter(
        TokenUsage.usage_date >= start_date,
        TokenUsage.usage_date <= end_date
    ).first()
    
    # 每日使用量
    daily_usage = db.query(
        TokenUsage.usage_date,
        func.sum(TokenUsage.total_tokens).label("daily_tokens"),
        func.count(TokenUsage.id).label("daily_requests")
    ).filter(
        TokenUsage.usage_date >= start_date,
        TokenUsage.usage_date <= end_date
    ).group_by(TokenUsage.usage_date).all()
    
    return {
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "days": days,
        },
        "users": {
            "total": total_users,
            "active": active_users,
        },
        "usage": {
            "total_tokens": total_usage.total_tokens or 0,
            "daily_breakdown": [
                {
                    "date": row.usage_date.isoformat(),
                    "tokens": row.daily_tokens,
                    "requests": row.daily_requests,
                }
                for row in daily_usage
            ],
        },
    }
