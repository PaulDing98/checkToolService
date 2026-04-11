"""
ORM 模型定义
5 张核心表：users, inspection_tasks, inspection_results, hazards, system_configs
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean
)
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    """用户/检查员/管理员 统一用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    name = Column(String(50), nullable=False, comment="真实姓名")
    role = Column(String(30), nullable=False, default="检查员", comment="角色：检查员/系统管理员/一线巡检员")
    employee_id = Column(String(20), unique=True, nullable=False, comment="工号")
    avatar_url = Column(String(255), default="", comment="头像地址")
    total_inspections = Column(Integer, default=0, comment="累计检查次数")
    reward_points = Column(Integer, default=0, comment="积分奖励")
    # 管理后台扩展字段
    phone = Column(String(20), default="", comment="手机号")
    area = Column(String(50), default="", comment="责任区域")
    status = Column(String(10), default="正常", comment="账号状态：正常/已禁用")
    last_login = Column(String(50), default="", comment="最后登录时间")
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联
    assigned_tasks = relationship("InspectionTask", back_populates="assignee")
    inspection_results = relationship("InspectionResult", back_populates="inspector")


class InspectionTask(Base):
    """巡检任务表"""
    __tablename__ = "inspection_tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="任务展示名称")
    unit = Column(String(100), nullable=True, comment="被检单位/场所全称")
    type = Column(String(20), nullable=False, default="Regular", comment="Regular/Complaint/Special")
    venue_type = Column(String(20), nullable=True, comment="商铺/工厂/集宿楼")
    deadline = Column(String(50), nullable=False, comment="截止时间")
    location = Column(String(200), nullable=False, comment="地址")
    distance = Column(String(20), nullable=False, default="0m", comment="距离")
    image_url = Column(String(255), default="", comment="场所图片")
    status = Column(String(20), nullable=False, default="Available", comment="Available/InProgress/Completed")
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True, comment="领取人")
    # 管理后台扩展字段
    category = Column(String(30), default="", comment="巡检类型：消防巡检/安全用电/专项检查/日常复查")
    area = Column(String(50), default="", comment="责任区域")
    inspector_name = Column(String(50), default="", comment="指派检查员姓名")
    priority = Column(String(10), default="中", comment="优先级：高/中/低")
    score = Column(Integer, nullable=True, comment="检查得分")
    process_status = Column(String(20), default="检查", comment="流程阶段：检查/定期复检/整改复检")
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联
    assignee = relationship("User", back_populates="assigned_tasks")
    result = relationship("InspectionResult", back_populates="task", uselist=False)


class InspectionResult(Base):
    """巡检结果表"""
    __tablename__ = "inspection_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("inspection_tasks.id"), nullable=False)
    inspector_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    score = Column(Integer, nullable=False, default=0, comment="综合评分 0-100")
    hazard_ids = Column(Text, default="", comment="隐患 ID 列表，逗号分隔")
    special_scenarios = Column(Text, default="", comment="特殊场景，逗号分隔")
    gps_location = Column(String(200), default="", comment="GPS 经纬度")
    venue_type = Column(String(50), default="", comment="巡检场合")
    remarks = Column(Text, default="", comment="备注信息")
    result = Column(String(20), default="合格", comment="检查结果：合格/不合格")
    contact_name = Column(String(50), default="", comment="联系人")
    contact_phone = Column(String(20), default="", comment="联系电话")
    images = Column(Text, default="", comment="图片路径列表，逗号分隔")
    level = Column(String(20), default="", comment="评级：优秀/良好/合格/不合格")
    inspection_no = Column(String(50), default="", comment="检查单号")
    snapshot_data = Column(Text, default="", comment="JSON 序列化的数据快照，防止误操作丢失")
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联
    task = relationship("InspectionTask", back_populates="result")
    inspector = relationship("User", back_populates="inspection_results")


class Hazard(Base):
    """隐患字典表"""
    __tablename__ = "hazards"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(10), unique=True, nullable=False, comment="隐患编码如 h1")
    label = Column(String(50), nullable=False, comment="隐患名称")
    risk = Column(String(10), nullable=False, default="Low", comment="High/Medium/Low/None")


class SystemConfig(Base):
    """系统配置表 — Settings 页场合/场景配置"""
    __tablename__ = "system_configs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    type = Column(String(20), nullable=False, comment="occasion 或 scenario")
    label = Column(String(50), nullable=False, comment="配置项名称")
    icon = Column(String(50), default="drag_indicator", comment="图标名称")
    icon_color = Column(String(30), default="", comment="图标颜色 CSS 类")
    disabled = Column(Boolean, default=False, comment="是否禁用")
    sort_order = Column(Integer, default=0, comment="排序序号")
