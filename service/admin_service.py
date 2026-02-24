"""
管理后台业务逻辑层
"""

from sqlalchemy.orm import Session
from repository import admin_repo
from model.models import User, InspectionTask, SystemConfig
from datetime import datetime, timedelta
import hashlib
from typing import Optional

def get_dashboard_data(db: Session):
    """聚合 Dashboard 所需的所有数据"""
    stats = admin_repo.get_dashboard_stats(db)
    hazard_rank = admin_repo.get_hazard_rank(db)
    trend = admin_repo.get_score_trend(db)
    
    return {
        "stats": {
            "total_inspections": f"{stats['total_inspections']:,}",
            "pending_hazards": str(stats['pending_hazards']),
            "avg_score": str(stats['avg_score']),
            "completion_rate": f"{stats['completion_rate']}%",
            "total_trend": "+12%", # 模拟环比
            "hazard_trend": "需紧急关注",
            "score_trend": "优于上周",
            "completion_trend": "达成目标"
        },
        "hazard_rank": hazard_rank,
        "trend": trend
    }

def create_worker(db: Session, name: str, phone: str, role: str):
    """创建新员工"""
    # 检查手机号是否已存在
    exists = admin_repo.get_personnel_by_phone(db, phone)
    if exists:
        raise ValueError("该手机号已注册")
        
    # 默认密码 123456
    pwd = "123456"
    # 使用 hashlib.sha256 进行哈希 (与 auth_service 保持一致)
    # 盐值固定为 "safety-guard-salt-2024"
    salt = "safety-guard-salt-2024"
    hashed = hashlib.sha256((salt + pwd).encode("utf-8")).hexdigest()
    
    user = User(
        username=phone, # 手机号作为用户名
        password_hash=hashed,
        name=name,
        role=role,
        employee_id=f"E{datetime.now().strftime('%m%d%M')}", # 简易工号
        phone=phone,
        status="正常",
        avatar_url="",
        last_login="从未登录"
    )
    return admin_repo.create_personnel(db, user)

def create_task_dispatch(db: Session, data: dict):
    """创建并分发任务"""
    task = InspectionTask(
        name=data['unit'], # 映射为模型中的 name 字段
        category=data['category'],
        area=data['area'],
        priority=data['priority'],
        venue_type="商铺", # 默认值
        deadline=data['deadline'] or (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"),
        location=f"{data['area']} {data['unit']}",
        distance="500m", # 模拟数据
        status="Available",
        inspector_name=data['inspector'], # 仅记录名字，用于展示
    )
    
    # 如果指定了检查员，尝试关联 ID
    if data['inspector']:
        # 简单查找逻辑，实际应更严谨
        inspector = db.query(User).filter(User.name == data['inspector']).first()
        if inspector:
            task.assigned_to = inspector.id
            task.status = "InProgress"
            
    return admin_repo.create_task(db, task)

def add_config(db: Session, type: str, label: str):
    """添加配置项"""
    # 映射图标与颜色
    config_meta = {
        "area": {"icon": "location_on", "color": "text-green-500"},
        "occasion": {"icon": "storefront", "color": "text-blue-500"},
        "scenario": {"icon": "category", "color": "text-purple-500"},
        "hazard": {"icon": "warning", "color": "text-orange-500"},
    }
    meta = config_meta.get(type, {"icon": "settings", "color": "text-slate-500"})
    
    config = SystemConfig(
        type=type,
        label=label,
        icon=meta["icon"],
        icon_color=meta["color"],
        disabled=False,
        sort_order=0
    )
    return admin_repo.create_config(db, config)
