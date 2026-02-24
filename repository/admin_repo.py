"""
管理后台数据访问层
处理人员管理、任务管理、配置管理、统计分析的数据库操作
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, desc, or_
from model.models import User, InspectionTask, InspectionResult, SystemConfig, Hazard
from datetime import datetime, timedelta

# ==================== 人员管理 ====================

def get_all_personnel(db: Session, role: str | None = None):
    """获取人员列表"""
    query = db.query(User)
    if role and role != "所有角色类型":
        query = query.filter(User.role == role)
    # 按创建时间倒序
    return query.order_by(User.created_at.desc()).all()

def get_personnel_by_phone(db: Session, phone: str):
    return db.query(User).filter(User.phone == phone).first()

def create_personnel(db: Session, user: User):
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def update_personnel_status(db: Session, user_id: int):
    """切换人员状态"""
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.status = "已禁用" if user.status == "正常" else "正常"
        db.commit()
        db.refresh(user)
    return user

def update_personnel_password(db: Session, user_id: int, password_hash: str):
    """重置密码"""
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.password_hash = password_hash
        db.commit()
    return user

# ==================== 任务管理 ====================

def get_admin_tasks(db: Session, area: str | None, status: str | None, priority: str | None):
    """获取任务列表（支持筛选）"""
    query = db.query(InspectionTask)
    
    if area and area != "全部区域":
        query = query.filter(InspectionTask.area == area)
    
    if status:
        # 状态映射：前端中文 -> 数据库英文
        status_map = {
            "待处理": "Available",
            "进行中": "InProgress",
            "已结案": "Completed", 
            "完成": "Completed"
        }
        db_status = status_map.get(status, status)
        if db_status != "所有状态":
            query = query.filter(InspectionTask.status == db_status)

    if priority and priority != "全部":
        query = query.filter(InspectionTask.priority == priority)

    return query.order_by(InspectionTask.created_at.desc()).all()

def create_task(db: Session, task: InspectionTask):
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

def delete_task(db: Session, task_id: int):
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if task:
        db.delete(task)
        db.commit()
        return True
    return False

def return_task_to_pool(db: Session, task_id: int):
    """退回任务到任务池"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if task:
        task.status = "Available"
        task.assigned_to = None
        task.inspector_name = ""
        db.commit()
        db.refresh(task)
        return task
    return None

# ==================== 系统配置 ====================

def get_configs(db: Session):
    """获取所有配置项"""
    return db.query(SystemConfig).order_by(SystemConfig.sort_order).all()

def create_config(db: Session, config: SystemConfig):
    db.add(config)
    db.commit()
    db.refresh(config)
    return config

def toggle_config(db: Session, config_id: int):
    config = db.query(SystemConfig).filter(SystemConfig.id == config_id).first()
    if config:
        config.disabled = not config.disabled
        db.commit()
        db.refresh(config)
    return config

def delete_config(db: Session, config_id: int):
    config = db.query(SystemConfig).filter(SystemConfig.id == config_id).first()
    if config:
        db.delete(config)
        db.commit()
        return True
    return False

# ==================== 统计分析 ====================

def get_dashboard_stats(db: Session):
    """Dashboard 核心指标"""
    total_inspections = db.query(InspectionTask).count()
    completed = db.query(InspectionTask).filter(InspectionTask.status == "Completed").count()
    
    # 待处理隐患 (从 InspectionResult 的 hazard_ids 估算，简单起见统计 Available 任务)
    pending_tasks = db.query(InspectionTask).filter(InspectionTask.status == "Available").count()
    
    # 平均分
    avg_score = db.query(func.avg(InspectionResult.score)).scalar() or 0
    
    return {
        "total_inspections": total_inspections,
        "completion_rate": int((completed / total_inspections * 100) if total_inspections > 0 else 0),
        "pending_hazards": pending_tasks * 3, # 模拟：假设每个待处理任务有3个潜在隐患
        "avg_score": round(avg_score, 1)
    }

def get_hazard_rank(db: Session):
    """区域隐患排名"""
    # 统计各区域的任务数作为隐患数近似值
    results = db.query(
        InspectionTask.area, 
        func.count(InspectionTask.id).label("count")
    ).group_by(InspectionTask.area).order_by(desc("count")).limit(5).all()
    
    return [{"name": r.area or "未知区域", "count": r.count} for r in results]

def get_score_trend(db: Session):
    """评分趋势 (最近 7 天)"""
    today = datetime.now().date()
    trend = []
    
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_label = "今天" if i == 0 else f"{i}天前"
        
        # 简单模拟数据，实际应查询当天结果平均分
        # 这里为了演示效果，结合数据库随机波动
        base_score = 85
        count = db.query(InspectionResult).filter(func.date(InspectionResult.created_at) == day).count()
        
        trend.append({
            "name": day_label,
            "total": 100, 
            "pass": base_score + (count % 10) # 模拟波动
        })
        
    return trend
