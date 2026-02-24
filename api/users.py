"""
用户信息路由
"""

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from api.deps import get_current_user
from model.models import User, Hazard, SystemConfig
from schema.schemas import UserInfo, UserStats, HazardResponse, MessageResponse, SystemConfigItem
from service import user_service
import os
import uuid

router = APIRouter(prefix="/users", tags=["用户管理"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.get("/me", response_model=UserInfo)
def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """获取当前用户基本信息"""
    return current_user


@router.get("/me/stats", response_model=UserStats)
def get_current_user_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户统计数据"""
    return user_service.get_user_stats(db, current_user.id)


@router.get("/hazards", response_model=list[HazardResponse])
def get_hazards(db: Session = Depends(get_db)):
    """获取隐患字典列表"""
    hazards = db.query(Hazard).all()
    return [HazardResponse(id=h.code, label=h.label, risk=h.risk) for h in hazards]


@router.post("/upload/image", response_model=MessageResponse)
async def upload_image(file: UploadFile = File(...)):
    """
    图片上传接口
    保存到 uploads 目录，返回文件路径
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只允许上传图片文件")

    ext = os.path.splitext(file.filename or "img.jpg")[1]
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    return MessageResponse(message=f"/uploads/{filename}", success=True)


@router.get("/settings", response_model=list[SystemConfigItem])
def get_system_settings(db: Session = Depends(get_db)):
    """获取系统通用配置（场合、场景、隐患类型等）"""
    configs = db.query(SystemConfig).filter(SystemConfig.disabled == False).all()
    return [
        SystemConfigItem(
            id=str(c.id),
            type=c.type,
            label=c.label,
            icon=c.icon,
            iconColor=c.icon_color,
            disabled=c.disabled
        ) for c in configs
    ]
