"""
Pydantic Schemas - 用户相关
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


# =============================================================================
# 请求 Schema
# =============================================================================

class UserCreate(BaseModel):
    """用户注册"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    """用户登录"""
    username: str
    password: str


class TokenRequest(BaseModel):
    """令牌刷新请求"""
    refresh_token: str


class UserUpdate(BaseModel):
    """用户信息更新"""
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    daily_token_limit: Optional[int] = None
    daily_request_limit: Optional[int] = None


# =============================================================================
# 响应 Schema
# =============================================================================

class TokenResponse(BaseModel):
    """令牌响应"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # 过期时间（秒）


class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    email: str
    is_active: bool
    is_admin: bool
    daily_token_limit: Optional[int]
    daily_request_limit: Optional[int]
    created_at: datetime
    last_login_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class UserUsageStats(BaseModel):
    """用户使用统计"""
    today_tokens: int
    today_requests: int
    token_limit: int
    request_limit: int
    token_remaining: int
    request_remaining: int
    is_blocked: bool
