"""
认证业务逻辑
处理登录验证、JWT 令牌生成与解析
使用 hashlib 替代 passlib+bcrypt，避免版本兼容问题
"""

import os
import logging
import hashlib
import secrets
from datetime import datetime, timedelta
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from repository import user_repo

logger = logging.getLogger(__name__)

# NOTE: 生产环境应从环境变量读取密钥
SECRET_KEY = os.getenv("SECRET_KEY", "safety-guard-secret-key-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# 密码哈希盐值，固定以确保同一密码哈希一致
SALT = "safety-guard-salt-2024"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码：使用 SHA256 + 固定盐值"""
    expected = hashlib.sha256(f"{SALT}{plain_password}".encode()).hexdigest()
    return secrets.compare_digest(expected, hashed_password)


def hash_password(password: str) -> str:
    """哈希密码：使用 SHA256 + 固定盐值"""
    return hashlib.sha256(f"{SALT}{password}".encode()).hexdigest()


def create_access_token(user_id: int) -> str:
    """生成 JWT 令牌"""
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> int | None:
    """
    解析 JWT 令牌，返回 user_id
    解析失败返回 None
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub", 0))
        return user_id if user_id > 0 else None
    except (JWTError, ValueError) as e:
        logger.warning(f"Token decode failed: {e}")
        return None


def authenticate_user(db: Session, username: str, password: str):
    """
    验证用户凭据
    返回用户对象或 None
    """
    user = user_repo.get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
