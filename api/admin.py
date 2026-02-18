"""
管理后台 API 路由
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from schema.schemas import (
    LoginRequest, LoginResponse, 
    AdminTaskItem, AdminTaskCreate,
    PersonnelItem, PersonnelCreate,
    SystemConfigItem, SystemConfigCreate,
    MessageResponse
)
from service import auth_service, admin_service
from repository import admin_repo
from model.models import User

router = APIRouter(prefix="/admin", tags=["Admin"])

# ==================== 认证 ====================

@router.post("/login", response_model=LoginResponse)
def admin_login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """管理员登录"""
    user = auth_service.authenticate_user(db, login_data.username, login_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    # 简单权限检查
    if "管理员" not in user.role:
        pass # 暂不做严格拦截，方便测试
        
    access_token = auth_service.create_access_token(user_id=user.id)
    return LoginResponse(
        token=access_token,
        user_id=user.id,
        name=user.name,
        role=user.role,
        employee_id=user.employee_id
    )

# ==================== Dashboard ====================

@router.get("/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Dashboard 统计数据"""
    data = admin_service.get_dashboard_data(db)
    return data["stats"]

@router.get("/dashboard/hazard-chart")
def get_hazard_chart(db: Session = Depends(get_db)):
    """区域隐患图表"""
    data = admin_service.get_dashboard_data(db)
    return data["hazard_rank"]

@router.get("/dashboard/trend-chart")
def get_trend_chart(db: Session = Depends(get_db)):
    """趋势图表"""
    data = admin_service.get_dashboard_data(db)
    return data["trend"]

# ==================== 任务管理 ====================

@router.get("/tasks", response_model=list[AdminTaskItem])
def list_tasks(
    area: str = "全部区域", 
    status: str = "所有状态", 
    priority: str = "全部",
    db: Session = Depends(get_db)
):
    """任务列表"""
    tasks = admin_repo.get_admin_tasks(db, area, status, priority)
    return [
        AdminTaskItem(
            id=str(t.id),
            unit=t.name.split(" - ")[0] if " - " in t.name else t.name, # 简单解析
            category=t.category or t.type,
            area=t.area or "未知",
            inspector=t.inspector_name or (t.assignee.name if t.assignee else "待定"),
            inspectorInitial=(t.inspector_name[0] if t.inspector_name else "?") if not t.assignee else t.assignee.name[0],
            priority=t.priority,
            status={
                "Available": "待处理", "InProgress": "进行中", "Completed": "已结案"
            }.get(t.status, t.status),
            date=t.deadline, # 暂用截止日期
        ) for t in tasks
    ]

@router.post("/tasks")
def create_task(task: AdminTaskCreate, db: Session = Depends(get_db)):
    """创建任务"""
    admin_service.create_task_dispatch(db, task.dict())
    return MessageResponse(message="任务发布成功")

@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除任务"""
    if admin_repo.delete_task(db, task_id):
        return MessageResponse(message="删除成功")
    raise HTTPException(404, "任务不存在")

# ==================== 人员管理 ====================

@router.get("/personnel", response_model=list[PersonnelItem])
def list_personnel(role: str = "所有角色类型", db: Session = Depends(get_db)):
    """人员列表"""
    users = admin_repo.get_all_personnel(db, role)
    return [
        PersonnelItem(
            id=str(u.id),
            name=u.name,
            phone=u.phone or u.username,
            area=u.area or "系统分配",
            role=u.role,
            status=u.status,
            lastLogin=u.last_login or "从未登录",
            avatarInitial=u.name[0] if u.name else "?"
        ) for u in users
    ]

@router.post("/personnel")
def add_personnel(p: PersonnelCreate, db: Session = Depends(get_db)):
    """添加人员"""
    try:
        admin_service.create_worker(db, p.name, p.phone, p.role)
        return MessageResponse(message="添加成功")
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/personnel/{user_id}/toggle")
def toggle_personnel(user_id: int, db: Session = Depends(get_db)):
    """切换状态"""
    admin_repo.update_personnel_status(db, user_id)
    return MessageResponse(message="状态更新成功")

@router.post("/personnel/{user_id}/reset-password")
def reset_password(user_id: int, db: Session = Depends(get_db)):
    """重置密码"""
    # 默认重置为 123456 (使用服务层统一逻辑)
    default_pwd_hash = auth_service.hash_password("123456")
    admin_repo.update_personnel_password(db, user_id, default_pwd_hash)
    return MessageResponse(message="密码已重置为 123456")

# ==================== 系统配置 ====================

@router.get("/settings", response_model=list[SystemConfigItem])
def get_settings(db: Session = Depends(get_db)):
    """获取配置"""
    configs = admin_repo.get_configs(db)
    return [
        SystemConfigItem(
            id=str(c.id),
            type=c.type,
            label=c.label,
            icon=c.icon,
            iconColor=c.icon_color,
            disabled=c.disabled
        ) for c in configs
    ]

@router.post("/settings/items")
def add_setting(item: SystemConfigCreate, db: Session = Depends(get_db)):
    """新增配置"""
    admin_service.add_config(db, item.type, item.label)
    return MessageResponse(message="添加成功")

@router.put("/settings/{item_id}/toggle")
def toggle_setting(item_id: int, db: Session = Depends(get_db)):
    """切换配置状态"""
    admin_repo.toggle_config(db, item_id)
    return MessageResponse(message="更新成功")

@router.delete("/settings/{item_id}")
def delete_setting(item_id: int, db: Session = Depends(get_db)):
    """删除配置"""
    if admin_repo.delete_config(db, item_id):
        return MessageResponse(message="删除成功")
    raise HTTPException(404, "配置项不存在")

# ==================== 统计分析扩展 ====================

@router.get("/statistics/pie")
def get_pie_chart(db: Session = Depends(get_db)):
    """隐患类型分布（饼图）"""
    # 简单的模拟数据，或者未来实现真实的聚合
    # 这里直接返回静态结构以匹配前端
    return [
        { "name": "线路老化", "value": 42, "color": "#137fec" },
        { "name": "消防器材缺失", "value": 28, "color": "#60a5fa" },
        { "name": "通道占用", "value": 18, "color": "#a5b4fc" },
        { "name": "其他", "value": 12, "color": "#e2e8f0" },
    ]

