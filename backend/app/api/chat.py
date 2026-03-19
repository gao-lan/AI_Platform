"""
聊天 API
处理聊天请求、调用 LLM Provider、记录 token 使用
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, date
import logging

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.models.token_usage import TokenUsage
from app.schemas.chat import (
    ChatMessage,
    ChatStreamRequest,
    ChatResponse,
    ConversationResponse,
    StreamChunk,
)
from app.services.llm_provider import get_llm_provider
from app.services.rate_limit import RateLimitService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    发送消息（非流式）
    
    流程：
    1. 检查配额限制
    2. 调用 LLM Provider
    3. 保存消息到数据库
    4. 记录 token 使用
    5. 返回响应
    """
    # 检查配额
    rate_limit_service = RateLimitService(db)
    allowed, usage_info = rate_limit_service.check_and_consume(
        user_id=current_user.id,
        user=current_user,
        token_cost=100  # 预估成本，实际会后更新
    )
    
    if not allowed:
        if usage_info.get("blocked"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily limit exceeded. Please try again tomorrow.",
                headers={"X-RateLimit-Remaining": "0"}
            )
        else:
            error_type = usage_info.get("error", "limit_exceeded")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Quota exceeded: {error_type}",
                headers={
                    "X-RateLimit-Remaining-Tokens": str(usage_info.get("token_remaining", 0)),
                    "X-RateLimit-Remaining-Requests": str(usage_info.get("request_remaining", 0)),
                }
            )
    
    # 调用 LLM Provider
    provider = get_llm_provider()
    
    try:
        llm_response = await provider.chat(
            message=request.content,
            model_id=request.model_id,
            user_id=str(current_user.id)
        )
    except Exception as e:
        logger.error(f"LLM Provider error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM service error: {str(e)}"
        )
    
    # 获取或创建会话
    conversation = Conversation(
        user_id=current_user.id,
        model_id=request.model_id,
        title=request.content[:50] + "..." if len(request.content) > 50 else request.content,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.content,
    )
    db.add(user_message)
    
    # 保存助手消息
    usage = llm_response.get("usage", {})
    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=llm_response.get("content", ""),
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
        total_tokens=usage.get("total_tokens", 0),
        message_id=llm_response.get("message_id"),
    )
    db.add(assistant_message)
    
    # 记录 token 使用
    actual_tokens = usage.get("total_tokens", 0)
    token_usage = TokenUsage(
        user_id=current_user.id,
        conversation_id=conversation.id,
        message_id=assistant_message.id,
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
        total_tokens=actual_tokens,
        model_id=request.model_id,
        model_multiplier=1.0,  # 可从配置获取
        adjusted_tokens=actual_tokens,
        usage_date=date.today(),
    )
    db.add(token_usage)
    
    # 更新限流记录（修正实际消耗）
    if actual_tokens > 0:
        rate_limit = db.query(RateLimit).filter(
            RateLimit.user_id == current_user.id,
            RateLimit.usage_date == date.today()
        ).first()
        
        if rate_limit:
            # 扣除预估与实际的差值
            rate_limit.token_count = rate_limit.token_count - 100 + actual_tokens
            db.commit()
    
    db.commit()
    db.refresh(conversation)
    
    # 获取最新使用统计
    usage_stats = rate_limit_service.get_usage_stats(current_user.id, current_user)
    
    return {
        "conversation_id": conversation.id,
        "message_id": assistant_message.id,
        "content": assistant_message.content,
        "model_id": request.model_id,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
        "usage_stats": usage_stats,
    }


@router.post("/stream")
async def stream_message(
    request: ChatStreamRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    流式聊天（SSE）
    
    返回 Server-Sent Events 格式
    """
    from fastapi.responses import StreamingResponse
    import json
    
    # 检查配额（简化版，实际应类似非流式）
    rate_limit_service = RateLimitService(db)
    allowed, usage_info = rate_limit_service.check_and_consume(
        user_id=current_user.id,
        user=current_user,
        token_cost=100
    )
    
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily limit exceeded"
        )
    
    # 获取或创建会话
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
    else:
        conversation = Conversation(
            user_id=current_user.id,
            model_id=request.model_id,
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message,
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message,
    )
    db.add(user_message)
    db.commit()
    
    # 流式调用 LLM
    provider = get_llm_provider()
    
    async def generate():
        content_buffer = []
        prompt_tokens = 0
        completion_tokens = 0
        
        try:
            async for chunk in provider.chat_stream(
                message=request.message,
                conversation_id=str(conversation.id),
                model_id=request.model_id,
                user_id=str(current_user.id)
            ):
                # 解析 SSE 数据
                try:
                    data = json.loads(chunk)
                    content = data.get("answer", "")
                    if content:
                        content_buffer.append(content)
                        
                        # 发送内容块
                        yield f"data: {json.dumps({'type': 'content', 'data': content})}\n\n"
                    
                    # 收集 token 统计
                    if "usage" in data:
                        usage = data["usage"]
                        prompt_tokens = usage.get("prompt_tokens", 0)
                        completion_tokens = usage.get("completion_tokens", 0)
                except json.JSONDecodeError:
                    # 非 JSON 格式，直接发送
                    yield f"data: {json.dumps({'type': 'content', 'data': chunk})}\n\n"
        
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
            return
        
        # 保存助手消息
        total_tokens = prompt_tokens + completion_tokens
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content="".join(content_buffer),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
        )
        db.add(assistant_message)
        
        # 记录 token 使用
        token_usage = TokenUsage(
            user_id=current_user.id,
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            model_id=request.model_id,
            usage_date=date.today(),
        )
        db.add(token_usage)
        
        # 更新限流
        rate_limit = db.query(RateLimit).filter(
            RateLimit.user_id == current_user.id,
            RateLimit.usage_date == date.today()
        ).first()
        
        if rate_limit:
            rate_limit.token_count = rate_limit.token_count - 100 + total_tokens
            db.commit()
        
        db.commit()
        
        # 发送完成信号
        done_data = json.dumps({
            'type': 'done',
            'conversation_id': conversation.id,
            'message_id': assistant_message.id,
            'total_tokens': total_tokens
        })
        yield f"data: {done_data}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )
