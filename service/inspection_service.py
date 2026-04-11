"""
巡检业务逻辑
"""

import logging
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
from model.models import InspectionResult
from repository import inspection_repo, task_repo, user_repo
from schema.schemas import InspectionSubmit

logger = logging.getLogger(__name__)


def _calculate_level(score: int) -> str:
    """根据分数计算评级"""
    if score >= 85:
        return "优秀"
    elif score >= 70:
        return "良好"
    elif score >= 60:
        return "合格"
    else:
        return "不合格"


def submit_inspection(db: Session, data: InspectionSubmit, inspector_id: int) -> InspectionResult:
    """
    提交巡检结果
    1. 根据结果流转流程阶段
    2. 始终创建新的巡检结果记录，保留历史轨迹 (Log)
    3. 将任务标记为已完成
    4. 更新用户检查计数
    """
    task = task_repo.get_task_by_id(db, data.task_id)
    if not task:
        raise ValueError("任务不存在")

    # 流程流转逻辑
    old_status = task.process_status or "检查"
    if data.result == "不合格":
        new_process_status = "整改复检"
    else:
        # 合格的情况下，统一进入/维持 "定期复检"
        new_process_status = "定期复检"
    
    task.process_status = new_process_status

    # 始终创建新记录以保留历史 log
    result = InspectionResult(
        task_id=data.task_id,
        inspector_id=inspector_id,
        score=data.score,
        hazard_ids=",".join(data.hazard_ids),
        special_scenarios=",".join(data.special_scenarios),
        venue_type=data.venue_type or "",
        remarks=data.remarks,
        result=data.result,
        contact_name=data.contact_name,
        contact_phone=data.contact_phone,
        gps_location=data.gps_location,
        images=",".join(data.images),
        level=_calculate_level(data.score),
        snapshot_data=data.snapshot_data, # 保存快照
        created_at=datetime.utcnow(),
    )
    result = inspection_repo.create_result(db, result)

    # 标记任务为已完成
    task_repo.complete_task(db, data.task_id)

    # 更新用户统计
    user_repo.increment_inspection_count(db, inspector_id)

    logger.info(f"Inspector {inspector_id} {old_status}->{new_process_status} result created for task {data.task_id}, result={data.result}")
    return result

def get_inspection_history_by_task(db: Session, task_id: int):
    """获取指定任务的所有历史巡检记录"""
    return db.query(InspectionResult).filter(InspectionResult.task_id == task_id).order_by(desc(InspectionResult.created_at)).all()


def get_inspection_detail(db: Session, result_id: int):
    """获取巡检详情"""
    return inspection_repo.get_result_by_id(db, result_id)


def get_inspection_by_task(db: Session, task_id: int):
    """根据任务 ID 获取最新的巡检详情"""
    return db.query(InspectionResult).filter(InspectionResult.task_id == task_id).order_by(desc(InspectionResult.created_at)).first()


def get_history(db: Session, inspector_id: int | None = None):
    """获取巡检历史"""
    return inspection_repo.get_history(db, inspector_id)


def get_recent(db: Session, inspector_id: int, limit: int = 3):
    """获取最近完成的巡检"""
    return inspection_repo.get_recent(db, inspector_id, limit)
