"""
SQLAlchemy 数据库引擎 & 会话管理
使用 SQLite 作为数据库，文件存储在 backend/data/inspection.db
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# NOTE: 数据库文件存放在 backend/data 目录下，便于管理
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'inspection_v2.db')}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite 需要此配置以支持多线程
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """
    FastAPI 依赖注入：获取数据库会话
    请求结束后自动关闭连接
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
