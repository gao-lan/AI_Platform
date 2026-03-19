"""
API 路由定义
"""
from fastapi import APIRouter

from app.api import auth, chat, conversations, users, admin

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["认证"])
router.include_router(chat.router, prefix="/chat", tags=["聊天"])
router.include_router(conversations.router, prefix="/conversations", tags=["会话"])
router.include_router(users.router, prefix="/users", tags=["用户"])
router.include_router(admin.router, prefix="/admin", tags=["管理"])
