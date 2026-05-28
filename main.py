from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
import os
import uuid
from datetime import datetime

from app.core.config import settings
from app.models.schema import TaskInfo, TaskStatus
from app.utils.file_utils import save_upload_file, get_file_size
from app.core.task_state import tasks

# 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化
    print(f"🚀 UA-Replicator v{settings.VERSION} 启动成功")
    print(f"📂 上传目录: {os.path.abspath(settings.UPLOAD_DIR)}")
    print(f"📤 输出目录: {os.path.abspath(settings.OUTPUT_DIR)}")
    yield
    # 关闭时清理
    print("👋 服务已关闭")

app = FastAPI(
    title="UA-Replicator API",
    description="买量视频自动换皮系统API文档",
    version="0.1.0",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件服务
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/outputs", StaticFiles(directory=settings.OUTPUT_DIR), name="outputs")

@app.get("/")
async def root():
    return {
        "status": "running",
        "service": "UA-Replicator",
        "version": "0.1.0",
        "time": datetime.now().isoformat()
    }

@app.post("/api/upload", response_model=TaskInfo)
async def upload_video(file: UploadFile = File(...)):
    """上传视频文件，返回任务ID"""
    # 校验文件类型
    allowed_types = ["video/mp4", "video/avi", "video/mov", "video/x-matroska"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="不支持的视频格式，仅支持MP4/AVI/MOV/MKV")
    
    # 校验文件大小
    file_size = await get_file_size(file)
    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制，最大支持{settings.MAX_UPLOAD_SIZE//1024//1024}MB")
    
    # 保存文件
    task_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename)[1]
    save_path = os.path.join(settings.UPLOAD_DIR, f"{task_id}{ext}")
    
    await save_upload_file(file, save_path)
    
    # 创建任务
    task = TaskInfo(
        task_id=task_id,
        status=TaskStatus.PENDING,
        progress=0,
        message="视频上传完成，等待分析",
        created_at=datetime.now().timestamp(),
        updated_at=datetime.now().timestamp(),
        input_video=save_path
    )
    tasks[task_id] = task
    
    return task

@app.get("/api/task/{task_id}", response_model=TaskInfo)
async def get_task_status(task_id: str):
    """查询任务状态"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    return tasks[task_id]

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
