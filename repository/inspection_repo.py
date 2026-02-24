"""
巡检结果数据访问层
"""

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc
from model.models import InspectionResult, InspectionTask
from datetime import datetime, timedelta


def create_result(db: Session, result: InspectionResult) -> InspectionResult:
    """创建巡检结果"""
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


def get_result_by_id(db: Session, result_id: int) -> InspectionResult | None:
    """根据 ID 获取巡检结果"""
    return db.query(InspectionResult).options(joinedload(InspectionResult.task)).filter(InspectionResult.id == result_id).first()


def get_result_by_task_id(db: Session, task_id: int) -> InspectionResult | None:
    """根据任务 ID 获取巡检结果"""
    return db.query(InspectionResult).options(joinedload(InspectionResult.task)).filter(InspectionResult.task_id == task_id).first()


def get_history(db: Session, inspector_id: int | None = None) -> list[InspectionResult]:
    """获取巡检历史列表，按时间倒序"""
    query = db.query(InspectionResult).options(joinedload(InspectionResult.task))
    if inspector_id:
        query = query.filter(InspectionResult.inspector_id == inspector_id)
    return query.order_by(InspectionResult.created_at.desc()).all()


def get_recent(db: Session, inspector_id: int, limit: int = 3) -> list[InspectionResult]:
    """获取最近完成的巡检结果（按任务去重，取最新）"""
    # 子查询获取每个任务的最新的结果 ID
    subquery = (
        db.query(func.max(InspectionResult.id).label("max_id"))
        .filter(InspectionResult.inspector_id == inspector_id)
        .group_by(InspectionResult.task_id)
        .subquery()
    )
    
    return (
        db.query(InspectionResult)
        .options(joinedload(InspectionResult.task))
        .filter(InspectionResult.id.in_(subquery))
        .order_by(InspectionResult.created_at.desc())
        .limit(limit)
        .all()
    )


def get_today_completed_count(db: Session, inspector_id: int) -> int:
    """获取今日已完成的检查数量"""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    return (
        db.query(InspectionResult)
        .filter(
            InspectionResult.inspector_id == inspector_id,
            InspectionResult.created_at >= today_start,
        )
        .count()
    )


def get_avg_score(db: Session, inspector_id: int) -> float:
    """获取用户平均得分"""
    result = (
        db.query(func.avg(InspectionResult.score))
        .filter(InspectionResult.inspector_id == inspector_id)
        .scalar()
    )
    return round(result, 1) if result else 0.0
