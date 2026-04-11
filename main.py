"""
FastAPI 应用入口
配置 CORS、挂载路由、静态文件服务
"""

import os
import logging # Refreshed at 2026-02-24 14:40
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from database import engine, Base

# 导入所有模型以确保建表
from model.models import User, InspectionTask, InspectionResult, Hazard

# 导入路由
from api.auth import router as auth_router
from api.tasks import router as tasks_router
from api.inspections import router as inspections_router
from api.users import router as users_router
from api.admin import router as admin_router

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# 创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="安全卫士巡检系统 API",
    description="为安全卫士巡检系统前端 (App + Web) 提供的后端 RESTful API",
    version="1.1.0",
)

# CORS 配置：兼容 Web 管理端和 Capacitor 移动端
origins = [
    "http://localhost",             # Capacitor Android 默认
    "https://localhost",            # Capacitor 某些配置下的加密头
    "capacitor://localhost",        # Capacitor iOS 默认
    "http://localhost:3000",        # 前端开发环境
    "http://localhost:3001",        # 后端管理开发环境
    "http://106.14.9.44",           # 生产环境公网 IP
    "http://106.14.9.44:3001",      # 生产管理后台
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载路由，统一 /api 前缀
app.include_router(auth_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(inspections_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(admin_router, prefix="/api")

# 静态文件服务（图片上传目录）
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/")
def root():
    """健康检查"""
    return {"message": "安全卫士巡检系统 API 运行中", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
