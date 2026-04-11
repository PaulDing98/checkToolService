"""
巡检执行、详情、历史相关路由
"""

import os
import uuid
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from database import get_db
from api.deps import get_current_user
from model.models import User, Hazard
from schema.schemas import (
    InspectionSubmit,
    InspectionDetailResponse,
    InspectionHistoryItem,
    RecentInspectionItem,
    HazardResponse,
    MessageResponse,
)
from service import inspection_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/inspections", tags=["巡检管理"])

# 图片上传目录
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", "uploads")
# HACK: 由于路径层级问题，直接用绝对路径计算
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("", response_model=MessageResponse)
def submit_inspection(
    data: InspectionSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """提交巡检结果"""
    result = inspection_service.submit_inspection(db, data, current_user.id)
    return MessageResponse(message="提交成功", success=True)


@router.get("/history", response_model=list[InspectionHistoryItem])
def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取巡检历史列表"""
    results = inspection_service.get_history(db, current_user.id)
    items = []
    for r in results:
        task = r.task
        items.append(InspectionHistoryItem(
            id=r.id,
            task_name=task.name if task else "未知",
            location=task.location if task else "",
            time=r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "",
            score=r.score,
            level=r.level,
            image_url=task.image_url if task else "",
        ))
    return items


@router.get("/recent", response_model=list[RecentInspectionItem])
def get_recent(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取最近完成的巡检（工作台用）"""
    results = inspection_service.get_recent(db, current_user.id)
    items = []
    for r in results:
        task = r.task
        # 根据分数生成评级字母
        if r.score >= 85:
            score_letter = "A"
        elif r.score >= 70:
            score_letter = "B"
        else:
            score_letter = "C"

        items.append(RecentInspectionItem(
            id=task.id if task else r.id,
            name=task.name if task else "未知",
            location=task.location if task else "",
            score=score_letter,
            time=r.created_at.strftime("%H:%M") if r.created_at else "",
            verified=r.score >= 70,
            image_url=task.image_url if task else "",
        ))
    return items


@router.get("/by-task/{task_id}", response_model=InspectionDetailResponse)
def get_inspection_by_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """根据任务 ID 获取巡检详情"""
    result = inspection_service.get_inspection_by_task(db, task_id)
    if not result:
        raise HTTPException(status_code=404, detail="未找到巡检记录")
    return _build_detail_response(result)


@router.get("/{result_id}", response_model=InspectionDetailResponse)
def get_inspection_detail(
    result_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取巡检详情"""
    result = inspection_service.get_inspection_detail(db, result_id)
    if not result:
        raise HTTPException(status_code=404, detail="未找到巡检记录")
    return _build_detail_response(result)


def _build_detail_response(result) -> InspectionDetailResponse:
    """构建巡检详情响应（复用逻辑）"""
    task = result.task
    inspector = result.inspector

    hazard_ids = [h for h in result.hazard_ids.split(",") if h] if result.hazard_ids else []
    special_scenarios = [s for s in result.special_scenarios.split(",") if s] if result.special_scenarios else []
    images = [img for img in result.images.split(",") if img] if result.images else []

    # 生成检查单号
    date_str = result.created_at.strftime("%Y%m%d") if result.created_at else "00000000"
    inspection_no = f"INS-{date_str}-{result.id:04d}"

    return InspectionDetailResponse(
        id=result.id,
        task_id=result.task_id,
        task_name=task.name if task else "未知",
        task_image_url=task.image_url if task else "",
        task_location=task.location if task else "",
        inspector_name=inspector.name if inspector else "未知",
        score=result.score,
        hazard_ids=hazard_ids,
        special_scenarios=special_scenarios,
        venue_type=result.venue_type,
        images=images,
        level=result.level,
        created_at=result.created_at.strftime("%Y-%m-%d %H:%M") if result.created_at else "",
        inspection_no=inspection_no,
        remarks=result.remarks or "",
        result=result.result or "合格",
        contact_name=result.contact_name or "",
        contact_phone=result.contact_phone or "",
        process_status=task.process_status if task else "检查",
        snapshot_data=result.snapshot_data or ""
    )
