"""
巡检业务逻辑
"""

import logging
from datetime import datetime
from sqlalchemy.orm import Session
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
    1. 检查是否已存在该任务的结果，存在则更新，不存在则创建
    2. 将任务标记为已完成
    3. 更新用户检查计数
    """
    # 检查是否已存在结果
    existing_result = inspection_repo.get_result_by_task_id(db, data.task_id)
    
    if existing_result:
        # 更新记录
        existing_result.score = data.score
        existing_result.hazard_ids = ",".join(data.hazard_ids)
        existing_result.special_scenarios = ",".join(data.special_scenarios)
        existing_result.venue_type = data.venue_type or ""
        existing_result.remarks = data.remarks
        existing_result.result = data.result
        existing_result.contact_name = data.contact_name
        existing_result.contact_phone = data.contact_phone
        existing_result.gps_location = data.gps_location
        existing_result.images = ",".join(data.images)
        existing_result.level = _calculate_level(data.score)
        existing_result.created_at = datetime.utcnow() # 更新提交时间
        
        db.commit()
        db.refresh(existing_result)
        result = existing_result
    else:
        # 创建新记录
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
            created_at=datetime.utcnow(),
        )
        result = inspection_repo.create_result(db, result)

    # 标记任务为已完成（冗余操作但保证一致性）
    task_repo.complete_task(db, data.task_id)

    # 如果是第一次提交，更新用户统计（简单判断：如果之前没结果）
    if not existing_result:
        user_repo.increment_inspection_count(db, inspector_id)

    logger.info(f"Inspector {inspector_id} {'updated' if existing_result else 'submitted'} result for task {data.task_id}, score={data.score}")
    return result


def get_inspection_detail(db: Session, result_id: int):
    """获取巡检详情"""
    return inspection_repo.get_result_by_id(db, result_id)


def get_inspection_by_task(db: Session, task_id: int):
    """根据任务 ID 获取巡检详情"""
    return inspection_repo.get_result_by_task_id(db, task_id)


def get_history(db: Session, inspector_id: int | None = None):
    """获取巡检历史"""
    return inspection_repo.get_history(db, inspector_id)


def get_recent(db: Session, inspector_id: int, limit: int = 3):
    """获取最近完成的巡检"""
    return inspection_repo.get_recent(db, inspector_id, limit)
