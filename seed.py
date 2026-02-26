"""
数据库初始化脚本
"""

import sys
import os
from datetime import datetime, timedelta
import hashlib
from sqlalchemy.orm import Session

# 添加当前目录到 sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine, Base
from model.models import User, InspectionTask, InspectionResult, Hazard, SystemConfig

def init_db():
    db = SessionLocal()
    
    # 1. 检查是否已有数据
    if db.query(User).count() > 0:
        print("Database already seeded.")
        # 此时可能是旧数据，补充 SystemConfig 等新表数据
        seed_configs(db)
        db.close()
        return

    print("Seeding database...")
    
    # 2. 创建用户 (包含管理员和检查员)
    # 密码: admin123 -> SHA256 + Salt
    # NOTE: 必须与 auth_service.py 中的逻辑一致
    salt = "safety-guard-salt-2024"
    admin_pwd = hashlib.sha256(f"{salt}admin123".encode("utf-8")).hexdigest()
    user_pwd = hashlib.sha256(f"{salt}zhang123".encode("utf-8")).hexdigest()
    
    admin = User(
        username="admin",
        password_hash=admin_pwd,
        name="管理员",
        role="系统管理员",
        employee_id="A001",
        avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=Felix",
        phone="13800000000",
        area="全局",
        status="正常",
        last_login="2024-05-22 09:00"
    )
    
    inspector = User(
        username="zhang",
        password_hash=user_pwd,
        name="张工",
        role="一线巡检员",
        employee_id="E001",
        avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=Aneka",
        phone="13800000001",
        area="大兴村",
        status="正常",
        last_login="2024-05-22 08:30"
    )
    
    inspector2 = User(
        username="li",
        password_hash=user_pwd,
        name="李明",
        role="一线巡检员",
        employee_id="E002",
        avatar_url="",
        phone="13800000002",
        area="向阳村",
        status="正常",
        last_login="2024-05-21 18:00"
    )

    db.add(admin)
    db.add(inspector)
    db.add(inspector2)
    db.commit()
    
    # 3. 创建隐患字典
    hazards_data = [
        ("h1", "灭火器过期", "High"),
        ("h2", "疏散通道堵塞", "High"),
        ("h3", "电线裸露", "High"),
        ("h4", "安全出口标志缺失", "Medium"),
        ("h5", "堆放易燃杂物", "Medium"),
        ("h6", "消防栓损坏", "High"),
        ("h7", "应急灯故障", "Low"),
        ("h10", "线路老化", "High"),
        ("h11", "空开功率不足", "High"),
        ("h12", "线头裸露", "High"),
        ("h13", "飞线", "Medium"),
        ("h14", "私拉乱接", "High"),
        ("h15", "接地问题", "Medium"),
    ]
    
    for code, label, risk in hazards_data:
        db.add(Hazard(code=code, label=label, risk=risk))
    db.commit()
    
    # 4. 创建配置项
    seed_configs(db)
    
    # 5. 创建任务
    today = datetime.now().strftime("%Y-%m-%d")
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    tasks = [
        InspectionTask(
            name="大兴村中心小学 - 消防巡检",
            unit="大兴村中心小学",
            category="消防巡检",
            area="大兴村",
            type="Special",
            venue_type="集宿楼",
            priority="高",
            deadline=today,
            location="大兴村中心小学",
            distance="500m",
            status="Available",
            inspector_name="张工",
            assigned_to=inspector.id  # 初始分配给张工
        ),
        InspectionTask(
            name="世纪华联超市 - 安全用电",
            unit="世纪华联超市",
            category="安全用电",
            area="向阳村",
            type="Regular",
            venue_type="商铺",
            priority="中",
            deadline=today,
            location="向阳村世纪华联",
            distance="1.2km",
            status="Available", 
            inspector_name=""
        ),
        InspectionTask(
            name="永安加油站 - 专项检查",
            unit="永安加油站",
            category="专项检查",
            area="永安村",
            type="Complaint",
            venue_type="工厂",
            priority="高",
            deadline=tomorrow,
            location="永安大道88号",
            distance="2.5km",
            status="Available",
            inspector_name="李明"
        ),
        InspectionTask(
            name="万家便利店 - 日常复查",
            unit="万家便利店",
            category="日常复查",
            area="胜利村",
            type="Regular",
            venue_type="商铺",
            priority="低",
            deadline=today,
            location="胜利村村口",
            distance="800m",
            status="Completed", # 已完成
            inspector_name="张工"
        )
    ]
    
    for t in tasks:
        db.add(t)
    db.commit()
    
    # 6. 创建一些完成的历史记录
    # 模拟万家便利店的检查结果
    completed_task = tasks[3]
    result = InspectionResult(
        task_id=completed_task.id,
        inspector_id=inspector.id,
        score=95,
        hazard_ids="h4",
        special_scenarios="电池/电瓶",
        gps_location="120.123,30.456",
        images="/uploads/demo1.jpg",
        level="优秀",
        inspection_no=f"INS{datetime.now().strftime('%Y%m%d%H%M')}",
        created_at=datetime.now() - timedelta(hours=2)
    )
    db.add(result)
    
    # 更新用户统计
    inspector.total_inspections = 1
    inspector.reward_points = 10
    
    db.commit()
    print("Database seeded successfully!")

def seed_configs(db: Session):
    """单独补充配置数据"""
    if db.query(SystemConfig).count() > 0:
        # 如果已经有了，检查是否需要补充 hazard 类型
        if db.query(SystemConfig).filter(SystemConfig.type == "hazard").count() == 0:
            hazards = [
                SystemConfig(type="hazard", label="线路老化", icon="warning", icon_color="text-orange-500"),
                SystemConfig(type="hazard", label="空开功率不足", icon="warning", icon_color="text-orange-500"),
                SystemConfig(type="hazard", label="线头裸露", icon="warning", icon_color="text-orange-500"),
                SystemConfig(type="hazard", label="飞线", icon="warning", icon_color="text-orange-500"),
                SystemConfig(type="hazard", label="私拉乱接", icon="warning", icon_color="text-orange-500"),
                SystemConfig(type="hazard", label="接地问题", icon="warning", icon_color="text-orange-500"),
            ]
            for c in hazards:
                db.add(c)
            db.commit()
        return
        
    configs = [
        SystemConfig(type="occasion", label="商铺", icon="drag_indicator"),
        SystemConfig(type="occasion", label="工厂", icon="drag_indicator"),
        SystemConfig(type="occasion", label="集宿楼", icon="drag_indicator", disabled=True),
        SystemConfig(type="scenario", label="电池/电瓶", icon="battery_charging_full", icon_color="text-primary"),
        SystemConfig(type="scenario", label="危化品", icon="warning", icon_color="text-orange-500"),
        SystemConfig(type="hazard", label="线路老化", icon="warning", icon_color="text-orange-500"),
        SystemConfig(type="hazard", label="空开功率不足", icon="warning", icon_color="text-orange-500"),
        SystemConfig(type="hazard", label="线头裸露", icon="warning", icon_color="text-orange-500"),
        SystemConfig(type="hazard", label="飞线", icon="warning", icon_color="text-orange-500"),
        SystemConfig(type="hazard", label="私拉乱接", icon="warning", icon_color="text-orange-500"),
        SystemConfig(type="hazard", label="接地问题", icon="warning", icon_color="text-orange-500"),
    ]
    for c in configs:
        db.add(c)
    db.commit()

if __name__ == "__main__":
    init_db()
