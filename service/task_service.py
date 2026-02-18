"""
任务业务逻辑
"""

import logging
from sqlalchemy.orm import Session
from repository import task_repo

logger = logging.getLogger(__name__)


def get_task_pool(
    db: Session,
    areas: list[str] | None = None,
    venue_types: list[str] | None = None,
    sort_distance: str | None = None,
):
    """获取任务池列表，支持筛选和排序"""
    return task_repo.get_available_tasks(db, areas, venue_types, sort_distance)


def get_my_tasks(db: Session, user_id: int):
    """获取我的待执行任务"""
    return task_repo.get_user_tasks(db, user_id)


def claim_task(db: Session, task_id: int, user_id: int):
    """
    领取任务
    权限校验：只有 Available 状态的任务才能被领取
    """
    task = task_repo.claim_task(db, task_id, user_id)
    if not task:
        logger.warning(f"User {user_id} failed to claim task {task_id}")
    return task


def return_task(db: Session, task_id: int, user_id: int) -> bool:
    """
    退回任务
    权限校验：只能退回自己领取的任务
    """
    return task_repo.return_task(db, task_id, user_id)
