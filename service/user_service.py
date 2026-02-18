"""
用户业务逻辑
"""

from sqlalchemy.orm import Session
from repository import user_repo, inspection_repo, task_repo
from schema.schemas import UserStats


def get_user_info(db: Session, user_id: int):
    """获取用户基本信息"""
    return user_repo.get_user_by_id(db, user_id)


def get_user_stats(db: Session, user_id: int) -> UserStats:
    """
    获取用户统计数据
    汇总来自多个表的数据
    """
    user = user_repo.get_user_by_id(db, user_id)
    today_completed = inspection_repo.get_today_completed_count(db, user_id)
    pending_tasks = task_repo.get_user_tasks(db, user_id)
    avg_score = inspection_repo.get_avg_score(db, user_id)

    return UserStats(
        today_completed=today_completed,
        today_pending=len(pending_tasks),
        total_inspections=user.total_inspections if user else 0,
        reward_points=user.reward_points if user else 0,
        avg_score=avg_score,
    )
