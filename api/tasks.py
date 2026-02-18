"""
任务池 & 我的任务路由
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from api.deps import get_current_user
from model.models import User
from schema.schemas import TaskResponse, MessageResponse
from service import task_service

router = APIRouter(prefix="/tasks", tags=["任务管理"])


@router.get("", response_model=list[TaskResponse])
def get_task_pool(
    areas: str = Query(None, description="区域筛选，逗号分隔"),
    venue_types: str = Query(None, description="场合类型筛选，逗号分隔"),
    sort_distance: str = Query(None, description="距离排序：near/far"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    获取任务池列表
    支持按区域、场合类型筛选和距离排序
    """
    area_list = areas.split(",") if areas else None
    venue_list = venue_types.split(",") if venue_types else None
    tasks = task_service.get_task_pool(db, area_list, venue_list, sort_distance)
    return tasks


@router.get("/my", response_model=list[TaskResponse])
def get_my_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取我的待执行任务列表"""
    return task_service.get_my_tasks(db, current_user.id)


@router.post("/{task_id}/claim", response_model=MessageResponse)
def claim_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """领取任务"""
    task = task_service.claim_task(db, task_id, current_user.id)
    if not task:
        raise HTTPException(status_code=400, detail="任务不可领取，可能已被他人领取")
    return MessageResponse(message="领取成功")


@router.post("/{task_id}/return", response_model=MessageResponse)
def return_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """退回任务"""
    success = task_service.return_task(db, task_id, current_user.id)
    if not success:
        raise HTTPException(status_code=400, detail="退回失败，任务不属于当前用户")
    return MessageResponse(message="退回成功")
