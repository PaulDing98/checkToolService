from __future__ import annotations
"""
Pydantic 请求/响应 Schema 定义
用于 API 接口的参数校验与序列化
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ==================== 认证相关 ====================

class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class LoginResponse(BaseModel):
    """登录响应"""
    token: str
    user_id: int
    name: str
    role: str
    employee_id: str


class TokenData(BaseModel):
    """JWT 解码后的数据"""
    user_id: int


# ==================== 用户相关 ====================

class UserInfo(BaseModel):
    """用户基本信息"""
    id: int
    username: str
    name: str
    role: str
    employee_id: str
    avatar_url: str

    class Config:
        from_attributes = True


class UserStats(BaseModel):
    """用户统计数据"""
    today_completed: int = Field(0, description="今日已检")
    today_pending: int = Field(0, description="今日待检")
    total_inspections: int = Field(0, description="累计检查")
    reward_points: int = Field(0, description="积分奖励")
    avg_score: float = Field(0.0, description="平均得分")


# ==================== 任务相关 ====================

class TaskResponse(BaseModel):
    """任务列表项"""
    id: int
    name: str
    type: str
    venue_type: Optional[str] = None
    deadline: str
    location: str
    distance: str
    image_url: str
    status: str
    process_status: str = "检查"

    class Config:
        from_attributes = True


# ==================== 巡检结果相关 ====================

class InspectionSubmit(BaseModel):
    """提交巡检结果请求"""
    task_id: int
    score: int = Field(..., ge=0, le=100)
    hazard_ids: list[str] = Field(default_factory=list, description="选中的隐患编码列表")
    special_scenarios: list[str] = Field(default_factory=list, description="特殊场景列表")
    venue_type: Optional[str] = Field(None, description="巡检场合")
    gps_location: str = ""
    images: list[str] = Field(default_factory=list, description="图片路径列表")
    remarks: str = ""
    result: str = "合格"
    contact_name: str = ""
    contact_phone: str = ""
    snapshot_data: str = ""


class InspectionDetailResponse(BaseModel):
    """巡检详情响应"""
    id: int
    task_id: int
    task_name: str
    task_image_url: str
    task_location: str
    inspector_name: str
    score: int
    hazard_ids: list[str]
    special_scenarios: list[str]
    venue_type: Optional[str] = Field("", description="巡检场合")
    images: list[str]
    level: str
    created_at: str
    inspection_no: str = Field("", description="检查单号")
    remarks: str = ""
    result: str = "合格"
    contact_name: str = ""
    contact_phone: str = ""
    process_status: str = "检查"
    snapshot_data: str = ""


class InspectionHistoryItem(BaseModel):
    """历史记录列表项"""
    id: int
    task_name: str
    location: str
    time: str
    score: int
    level: str
    image_url: str


class RecentInspectionItem(BaseModel):
    """工作台最近完成项"""
    id: int
    name: str
    location: str
    score: str
    time: str
    verified: bool
    image_url: str = ""


# ==================== 隐患相关 ====================

class HazardResponse(BaseModel):
    """隐患字典项"""
    id: str
    label: str
    risk: str


# ==================== 通用 ====================

class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
    success: bool = True


# ==================== 管理后台专用 ====================

class AdminTaskItem(BaseModel):
    """管理后台任务列表项"""
    id: str
    unit: str
    category: str
    area: str
    inspector: str
    inspectorInitial: str
    priority: str
    status: str
    date: str
    score: Optional[int] = None


class AdminTaskCreate(BaseModel):
    """管理后台创建任务请求"""
    unit: str = Field(..., min_length=1, description="被检主体名称")
    category: str = Field("消防巡检", description="巡检类型")
    area: str = Field("", description="责任区域")
    inspector: str = Field("", description="指派检查员")
    priority: str = Field("中", description="优先级：高/中/低")
    deadline: str = Field("", description="截止日期")


class PersonnelItem(BaseModel):
    """管理后台人员列表项"""
    id: str
    name: str
    phone: str
    area: str
    role: str
    status: str
    lastLogin: str
    avatarInitial: str


class PersonnelCreate(BaseModel):
    """管理后台添加人员请求"""
    name: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., min_length=11, max_length=11)
    role: str = Field("一线巡检员")


class DashboardStats(BaseModel):
    """Dashboard 概览统计"""
    total_inspections: str
    pending_hazards: str
    avg_score: str
    completion_rate: str
    total_trend: str
    hazard_trend: str
    score_trend: str
    completion_trend: str


class ChartDataItem(BaseModel):
    """图表数据项"""
    name: str
    count: Optional[int] = None
    value: Optional[int] = None
    color: Optional[str] = None
    total: Optional[int] = None
    pass_count: Optional[int] = None
    score: Optional[int] = None
    prev: Optional[int] = None


class SystemConfigItem(BaseModel):
    """系统配置项"""
    id: str
    type: str = Field(..., description="occasion, scenario, hazard 或 area")
    label: str
    icon: str
    iconColor: Optional[str] = None
    disabled: bool = False

    class Config:
        from_attributes = True


class SystemConfigCreate(BaseModel):
    """新增配置项请求"""
    type: str = Field(..., description="occasion, scenario, hazard 或 area")
    label: str = Field(..., min_length=1)
