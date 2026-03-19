#!/bin/bash
# API 测试脚本
# 用于快速验证后端功能

BASE_URL="http://localhost:8000/api/v1"

echo "=== AI Gateway API 测试 ==="
echo ""

# 1. 健康检查
echo "1. 健康检查..."
curl -s "$BASE_URL/../health" | jq .
echo ""

# 2. 注册用户
echo "2. 注册用户..."
REGISTER_RESPONSE=$(curl -s -X POST "$BASE_URL/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123"
  }')
echo "$REGISTER_RESPONSE" | jq .
echo ""

# 3. 登录
echo "3. 登录..."
LOGIN_RESPONSE=$(curl -s -X POST "$BASE_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123"
  }')
echo "$LOGIN_RESPONSE" | jq .

# 提取令牌
ACCESS_TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r '.access_token')
echo ""
echo "Access Token: $ACCESS_TOKEN"
echo ""

# 4. 获取用户信息
echo "4. 获取用户信息..."
curl -s "$BASE_URL/users/me" \
  -H "Authorization: Bearer $ACCESS_TOKEN" | jq .
echo ""

# 5. 查看使用统计
echo "5. 查看使用统计..."
curl -s "$BASE_URL/users/me/usage" \
  -H "Authorization: Bearer $ACCESS_TOKEN" | jq .
echo ""

# 6. 发送聊天消息
echo "6. 发送聊天消息..."
CHAT_RESPONSE=$(curl -s -X POST "$BASE_URL/chat/message" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{
    "content": "你好，请介绍一下自己",
    "model_id": "dify-chat"
  }')
echo "$CHAT_RESPONSE" | jq .
echo ""

# 7. 获取会话列表
echo "7. 获取会话列表..."
curl -s "$BASE_URL/conversations" \
  -H "Authorization: Bearer $ACCESS_TOKEN" | jq .
echo ""

echo "=== 测试完成 ==="
