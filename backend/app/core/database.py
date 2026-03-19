"""
数据库连接管理
支持 PostgreSQL 和 SQLite，预留 Redis 扩展性
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool, StaticPool
from typing import Generator
from contextlib import contextmanager
import os

from app.core.config import get_settings

settings = get_settings()

# 检测是否为 SQLite
is_sqlite = settings.DATABASE_URL.startswith("sqlite:///")

# 创建数据库引擎
if is_sqlite:
    # SQLite 配置（无需连接池）
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=settings.DEBUG,
    )
else:
    # PostgreSQL 配置（使用连接池）
    engine = create_engine(
        settings.DATABASE_URL,
        poolclass=QueuePool,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        echo=settings.DEBUG,
    )

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基类
Base = declarative_base()


def get_db() -> Generator:
    """
    获取数据库会话依赖
    用于 FastAPI 依赖注入
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """
    数据库会话上下文管理器
    用于服务层手动管理会话
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


def init_db():
    """初始化数据库（创建所有表）"""
    # 导入所有模型确保表被创建
    from app.models import user, conversation, token_usage, rate_limit
    Base.metadata.create_all(bind=engine)
