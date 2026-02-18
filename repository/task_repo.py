"""
任务数据访问层
"""

from typing import Optional
from sqlalchemy.orm import Session
from model.models import InspectionTask


def get_available_tasks(
    db: Session,
    areas: list[str] | None = None,
    venue_types: list[str] | None = None,
    sort_distance: str | None = None,
) -> list[InspectionTask]:
    """
    获取任务池列表
    支持按区域、场合类型筛选，以及按距离排序
    """
    query = db.query(InspectionTask).filter(
        InspectionTask.status.in_(["Available", "InProgress"])
    )

    if areas:
        # 按区域筛选：location 包含任一区域名
        from sqlalchemy import or_
        conditions = [InspectionTask.location.contains(area) for area in areas]
        query = query.filter(or_(*conditions))

    if venue_types:
        query = query.filter(InspectionTask.venue_type.in_(venue_types))

    tasks = query.all()

    # NOTE: 距离排序在 Python 层面处理，因为 distance 字段是字符串形式（如 "500m"）
    if sort_distance:
        def parse_distance(t: InspectionTask) -> int:
            d = t.distance.replace("m", "").replace("k", "000")
            try:
                return int(d)
            except ValueError:
                return 0
        reverse = sort_distance == "far"
        tasks.sort(key=parse_distance, reverse=reverse)

    return tasks


def get_user_tasks(db: Session, user_id: int) -> list[InspectionTask]:
    """获取用户领取的待执行任务"""
    return db.query(InspectionTask).filter(
        InspectionTask.assigned_to == user_id,
        InspectionTask.status == "InProgress",
    ).all()


def get_task_by_id(db: Session, task_id: int) -> InspectionTask | None:
    """根据 ID 获取任务"""
    return db.query(InspectionTask).filter(InspectionTask.id == task_id).first()


def claim_task(db: Session, task_id: int, user_id: int) -> InspectionTask | None:
    """领取任务"""
    task = get_task_by_id(db, task_id)
    if task and task.status == "Available":
        task.status = "InProgress"
        task.assigned_to = user_id
        db.commit()
        db.refresh(task)
        return task
    return None


def return_task(db: Session, task_id: int, user_id: int) -> bool:
    """退回任务"""
    task = get_task_by_id(db, task_id)
    if task and task.assigned_to == user_id and task.status == "InProgress":
        task.status = "Available"
        task.assigned_to = None
        db.commit()
        return True
    return False


def complete_task(db: Session, task_id: int) -> None:
    """将任务标记为已完成"""
    task = get_task_by_id(db, task_id)
    if task:
        task.status = "Completed"
        db.commit()
