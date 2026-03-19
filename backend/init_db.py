# 数据库迁移脚本（简化版）
# 使用 SQLAlchemy 直接创建表，适合 MVP 阶段
# 后期可迁移到 Alembic 进行版本管理

from sqlalchemy import create_engine
from app.core.database import Base, engine
from app.core.config import get_settings

settings = get_settings()


def init_database():
    """初始化数据库（创建所有表）"""
    print(f"连接到数据库：{settings.DATABASE_URL}")
    
    # 导入所有模型确保表被创建
    from app.models import user, conversation, token_usage, rate_limit
    
    # 创建所有表
    Base.metadata.create_all(bind=engine)
    
    print("✅ 数据库表创建成功！")
    print("\n创建的表:")
    for table in Base.metadata.sorted_tables:
        print(f"  - {table.name}")


def drop_database():
    """删除所有表（危险操作！）"""
    print("⚠️  警告：这将删除所有表和数据！")
    confirm = input("确认删除？(yes/no): ")
    
    if confirm.lower() != "yes":
        print("已取消")
        return
    
    # 导入所有模型
    from app.models import user, conversation, token_usage, rate_limit
    
    # 删除所有表
    Base.metadata.drop_all(bind=engine)
    
    print("✅ 所有表已删除")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "init":
            init_database()
        elif command == "drop":
            drop_database()
        else:
            print("用法：python init_db.py [init|drop]")
    else:
        init_database()
