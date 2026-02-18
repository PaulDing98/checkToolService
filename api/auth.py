"""
认证路由
处理登录和登出接口
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from schema.schemas import LoginRequest, LoginResponse, MessageResponse
from service import auth_service

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """
    用户登录
    验证用户名/密码后返回 JWT token
    """
    user = auth_service.authenticate_user(db, req.username, req.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    token = auth_service.create_access_token(user.id)
    return LoginResponse(
        token=token,
        user_id=user.id,
        name=user.name,
        role=user.role,
        employee_id=user.employee_id,
    )


@router.post("/logout", response_model=MessageResponse)
def logout():
    """
    登出
    前端清除本地 token 即可，后端无需特殊处理
    """
    return MessageResponse(message="已登出")
