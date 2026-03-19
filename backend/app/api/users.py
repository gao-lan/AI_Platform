"""
用户 API
查看和更新自己的信息
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    get_current_active_user,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate, UserUsageStats
from app.services.rate_limit import RateLimitService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
def get_my_info(
    current_user: User = Depends(get_current_active_user)
):
    """获取当前用户信息"""
    return current_user


@router.put("/me", response_model=UserResponse)
def update_my_info(
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """更新用户信息"""
    # 更新用户名
    if user_update.username is not None:
        existing = db.query(User).filter(
            User.username == user_update.username,
            User.id != current_user.id
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
        
        current_user.username = user_update.username
    
    # 更新邮箱
    if user_update.email is not None:
        existing = db.query(User).filter(
            User.email == user_update.email,
            User.id != current_user.id
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        current_user.email = user_update.email
    
    # 更新配额
    if user_update.daily_token_limit is not None:
        current_user.daily_token_limit = user_update.daily_token_limit
    
    if user_update.daily_request_limit is not None:
        current_user.daily_request_limit = user_update.daily_request_limit
    
    db.commit()
    db.refresh(current_user)
    
    return current_user


@router.get("/me/usage", response_model=UserUsageStats)
def get_my_usage(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取当前用户使用统计"""
    rate_limit_service = RateLimitService(db)
    stats = rate_limit_service.get_usage_stats(current_user.id, current_user)
    
    return UserUsageStats(**stats)
