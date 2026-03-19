"""
应用配置管理
支持从环境变量加载配置，预留 Redis 扩展性
"""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = "AI Gateway"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"
    
    # 数据库配置
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/ai_gateway_dev"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    
    # Redis 配置（预留扩展性）
    USE_REDIS: bool = False
    REDIS_URL: str = "redis://localhost:6379/0"
    RATE_LIMIT_BACKEND: str = "database"  # database | redis
    
    # JWT 配置
    JWT_SECRET_KEY: str = "your-jwt-secret-key"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Dify API 配置
    DIFY_API_URL: str = "https://api.dify.ai/v1"
    DIFY_API_KEY: str = ""
    SUPPORTED_MODELS: str = "dify-chat:Dify 聊天：dify,dify-agent:Dify 智能助手：dify"
    
    # 配额配置
    DEFAULT_DAILY_TOKEN_LIMIT: int = 10000
    DEFAULT_DAILY_REQUEST_LIMIT: int = 100
    MODEL_TOKEN_MULTIPLIER: str = "dify-chat:1,dify-agent:1"
    
    # 服务端口配置
    BACKEND_PORT: int = 8765  # 避免与 Dify 的 8000/8001 冲突
    
    # LLM Provider 配置（支持无缝切换）
    # 可选值：dify, langchain, agno, mock
    LLM_PROVIDER: str = "dify"
    
    # 前端配置
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def cors_origins_list(self) -> list[str]:
        """解析 CORS 来源列表"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    @property
    def supported_models_list(self) -> list[dict]:
        """解析支持的模型列表"""
        models = []
        for model_str in self.SUPPORTED_MODELS.split(","):
            parts = model_str.strip().split(":")
            if len(parts) >= 3:
                models.append({
                    "id": parts[0],
                    "name": parts[1],
                    "provider": parts[2]
                })
        return models
    
    @property
    def model_token_multipliers(self) -> dict[str, float]:
        """解析模型 token 倍数"""
        multipliers = {}
        for item in self.MODEL_TOKEN_MULTIPLIER.split(","):
            parts = item.strip().split(":")
            if len(parts) == 2:
                multipliers[parts[0]] = float(parts[1])
        return multipliers
    
    def is_redis_enabled(self) -> bool:
        """检查 Redis 是否启用"""
        return self.USE_REDIS and self.RATE_LIMIT_BACKEND == "redis"


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()
