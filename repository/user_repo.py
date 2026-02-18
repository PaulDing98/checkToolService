"""
用户数据访问层
"""

from sqlalchemy.orm import Session
from model.models import User


from sqlalchemy import or_

def get_user_by_username(db: Session, identifier: str) -> User | None:
    """
    根据标识符查询用户
    支持：用户名、手机号、真实姓名
    """
    return db.query(User).filter(
        or_(
            User.username == identifier,
            User.phone == identifier,
            User.name == identifier
        )
    ).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """根据 ID 查询用户"""
    return db.query(User).filter(User.id == user_id).first()


def increment_inspection_count(db: Session, user_id: int) -> None:
    """完成一次检查后累加计数"""
    user = get_user_by_id(db, user_id)
    if user:
        user.total_inspections += 1
        user.reward_points += 10  # NOTE: 每次检查奖励 10 积分
        db.commit()
