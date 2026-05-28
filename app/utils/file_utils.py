import os
import shutil
from fastapi import UploadFile
from typing import Optional
import cv2
import numpy as np
from PIL import Image
import uuid
from app.core.config import settings

async def save_upload_file(upload_file: UploadFile, save_path: str) -> None:
    """保存上传的文件到本地"""
    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)

async def get_file_size(upload_file: UploadFile) -> int:
    """获取上传文件的大小"""
    upload_file.file.seek(0, os.SEEK_END)
    size = upload_file.file.tell()
    upload_file.file.seek(0)
    return size

def generate_temp_path(prefix: str = "", ext: str = ".png") -> str:
    """生成临时文件路径"""
    filename = f"{prefix}{uuid.uuid4()}{ext}"
    return os.path.join(settings.CACHE_DIR, filename)

def save_frame(frame: np.ndarray, path: Optional[str] = None) -> str:
    """保存视频帧到文件"""
    if path is None:
        path = generate_temp_path("frame_", ".png")
    cv2.imwrite(path, frame)
    return path

def load_image(path: str) -> np.ndarray:
    """加载图像文件"""
    return cv2.imread(path, cv2.IMREAD_UNCHANGED)

def image_to_base64(image: np.ndarray, format: str = "png") -> str:
    """将图像转换为base64编码"""
    import base64
    _, buffer = cv2.imencode(f".{format}", image)
    return base64.b64encode(buffer).decode("utf-8")

def get_video_info(video_path: str) -> dict:
    """获取视频基本信息"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频文件: {video_path}")
    
    info = {
        "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "fps": int(cap.get(cv2.CAP_PROP_FPS)),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "duration_sec": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / int(cap.get(cv2.CAP_PROP_FPS))
    }
    cap.release()
    return info

def extract_frames(video_path: str, sample_interval: int = 6) -> list:
    """
    抽取视频帧
    sample_interval: 每N帧抽取1帧，默认每6帧抽1帧（30FPS下每秒5帧）
    返回: 列表格式 [(frame_idx, frame), ...]
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频文件: {video_path}")
    
    frames = []
    frame_idx = 0
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_idx % sample_interval == 0:
            frames.append((frame_idx, frame))
        
        frame_idx += 1
    
    cap.release()
    return frames

def clean_old_files(directory: str, max_age_hours: int = 24) -> None:
    """清理目录中超过指定时间的旧文件"""
    import time
    now = time.time()
    cutoff = now - (max_age_hours * 3600)
    
    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if os.path.isfile(filepath):
            if os.path.getmtime(filepath) < cutoff:
                os.remove(filepath)
