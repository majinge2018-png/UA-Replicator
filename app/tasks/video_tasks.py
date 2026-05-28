from celery import shared_task
from celery.utils.log import get_task_logger
import json
import os
from datetime import datetime
import traceback

from app.core.celery_app import celery
from app.core.config import settings
from app.models.schema import (
    VideoAnalysisResult, 
    VideoMeta, 
    MarketingStructure,
    MarketingSegment,
    PhysicsAndTrajectories,
    UIAndValueChanges,
    TaskStatus
)
from app.utils.file_utils import get_video_info, extract_frames, save_frame
from app.services.analysis_service import analyze_video_frames

logger = get_task_logger(__name__)

# 使用Redis进行分布式任务状态管理
from app.core.task_state import task_state_manager


def _update_task(task_id: str, **kwargs):
    """辅助函数：更新任务状态"""
    task_info = task_state_manager.get(task_id)
    if task_info:
        for key, value in kwargs.items():
            setattr(task_info, key, value)
        task_info.updated_at = datetime.now().timestamp()
        task_state_manager.set(task_id, task_info)


@shared_task(bind=True, name="video.analyze")
def analyze_video_task(self, task_id: str, video_path: str):
    """
    视频结构化分析任务（第一阶段）
    """
    try:
        # 更新任务状态
        _update_task(task_id, status=TaskStatus.PROCESSING, progress=10, 
                    message="开始分析视频元数据")
        logger.info(f"开始分析视频: task_id={task_id}, path={video_path}")
        
        # 1. 获取视频元数据
        video_meta_dict = get_video_info(video_path)
        video_meta = VideoMeta(**video_meta_dict)
        logger.info(f"视频元数据: {video_meta.dict()}")
        
        # 更新进度
        _update_task(task_id, progress=20, message="抽取视频帧")
        
        # 2. 抽取视频帧
        frames = extract_frames(video_path, sample_interval=6)  # 每6帧抽1帧，30FPS下每秒5帧
        logger.info(f"抽取到 {len(frames)} 帧")
        
        # 更新进度
        _update_task(task_id, progress=30, message="多维度语义分析")
        
        # 3. 多维度分析（语义流/轨迹流/数值流）
        analysis_result = analyze_video_frames(frames, video_meta)
        
        # 更新进度
        _update_task(task_id, progress=90, message="生成结构化结果")
        
        # 4. 保存分析结果
        result_path = os.path.join(settings.OUTPUT_DIR, f"{task_id}_analysis.json")
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(analysis_result.dict(), f, ensure_ascii=False, indent=2)
        
        # 完成任务
        _update_task(task_id, status=TaskStatus.COMPLETED, progress=100, 
                    message="视频分析完成")
        logger.info(f"视频分析完成: task_id={task_id}, 结果已保存到 {result_path}")
        
        return analysis_result.dict()
        
    except Exception as e:
        logger.error(f"视频分析失败: task_id={task_id}, error={str(e)}")
        logger.error(traceback.format_exc())
        
        # 更新任务状态为失败
        _update_task(task_id, status=TaskStatus.FAILED, error_msg=str(e))
        
        self.update_state(state="FAILURE", meta={"error": str(e)})
        raise e


@shared_task(bind=True, name="video.generate")
def generate_video_task(self, task_id: str, analysis_result: dict, style_config: dict):
    """
    视频生成任务（全流程）
    """
    try:
        _update_task(task_id, status=TaskStatus.PROCESSING, progress=0, 
                    message="开始生成视频")
        
        # TODO: 实现完整生成流程
        # 1. 资产重绘阶段
        # 2. 视频合成阶段
        # 3. UI与音效处理阶段
        
        # 占位，后期实现
        import time
        for i in range(10):
            time.sleep(1)
            progress = (i + 1) * 10
            _update_task(task_id, progress=progress, message=f"生成中: {progress}%")
        
        _update_task(task_id, status=TaskStatus.COMPLETED, progress=100, 
                    message="视频生成完成")
        
        return {"status": "success"}
        
    except Exception as e:
        logger.error(f"视频生成失败: task_id={task_id}, error={str(e)}")
        _update_task(task_id, status=TaskStatus.FAILED, error_msg=str(e))
        raise e