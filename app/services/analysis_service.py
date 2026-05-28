import cv2
import numpy as np
from typing import List, Tuple, Optional
import time

from app.models.schema import (
    VideoAnalysisResult,
    VideoMeta,
    MarketingStructure,
    MarketingSegment,
    MarketingSegmentType,
    PhysicsAndTrajectories,
    UIAndValueChanges,
    ElementColorType,
    OCRMilestone,
    CameraMovement,
    InteractiveElement
)
from app.utils.volc_client import VolcClient
from app.utils.ocr_utils import detect_text, parse_number_from_text
from app.utils.object_detector import detect_objects, track_object
from app.services.video_frame_service import video_frame_service
from app.services.trajectory_analysis import trajectory_analyzer
from app.services.ocr_analysis import ocr_analyzer

volc_client = VolcClient()

def log_info(message: str):
    """简单日志函数"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: {message}")

def analyze_video_frames(frames: List[Tuple[int, np.ndarray]], video_meta: VideoMeta) -> VideoAnalysisResult:
    """
    分析视频帧，返回完整的结构化结果
    包含：语义流分析、轨迹流分析、数值流分析
    """
    start_time = time.time()
    
    log_info(f"开始分析 {len(frames)} 帧视频")
    
    # 1. 语义流A：营销结构分析（Hook/Loop/CTA）
    log_info("第一步：营销语义结构分析")
    marketing_structure = video_frame_service.estimate_marketing_structure(video_meta, frames)
    
    # 2. 轨迹流B：物理轨迹与运动分析
    log_info("第二步：物理轨迹与运动分析")
    physics_and_trajectories = analyze_physics_and_trajectories(frames, video_meta)
    
    # 3. 数值流C：UI与数值变化分析
    log_info("第三步：UI与数值变化分析")
    ui_and_value_changes = analyze_ui_and_value_changes(frames, video_meta)
    
    # 计算耗时
    analysis_time_cost = time.time() - start_time
    
    result = VideoAnalysisResult(
        video_meta=video_meta,
        marketing_structure=marketing_structure,
        physics_and_trajectories=physics_and_trajectories,
        ui_and_value_changes=ui_and_value_changes,
        analysis_time_cost=analysis_time_cost
    )
    
    log_info(f"视频分析完成，耗时: {analysis_time_cost:.2f}秒")
    return result

def analyze_marketing_structure(frames: List[Tuple[int, np.ndarray]], video_meta: VideoMeta) -> MarketingStructure:
    """分析营销结构，划分Hook/Loop/CTA三个区域"""
    # TODO: 调用火山VLM模型分析每帧语义
    # 临时占位返回模拟数据，后期替换为真实实现
    total_frames = video_meta.total_frames
    
    # 简单规则：前1/3是Hook，中间1/2是Loop，最后1/6是CTA
    hook_end = int(total_frames * 0.33)
    gameplay_end = int(total_frames * 0.83)
    
    return MarketingStructure(
        hook_segment=MarketingSegment(
            frame_range=(0, hook_end),
            semantic_type="Castle_Under_Attack",
            confidence=0.95,
            type=MarketingSegmentType.HOOK
        ),
        gameplay_segment=MarketingSegment(
            frame_range=(hook_end + 1, gameplay_end),
            semantic_type="Multiplier_Gate_Runner",
            confidence=0.92,
            type=MarketingSegmentType.GAMEPLAY
        ),
        cta_segment=MarketingSegment(
            frame_range=(gameplay_end + 1, total_frames - 1),
            semantic_type="Player_Defeated_Popup",
            confidence=0.98,
            type=MarketingSegmentType.CTA
        )
    )

def analyze_physics_and_trajectories(frames: List[Tuple[int, np.ndarray]], video_meta: VideoMeta) -> PhysicsAndTrajectories:
    """分析物理轨迹：镜头运动、手势交互、物体运动"""
    return trajectory_analyzer.analyze_physics(frames, video_meta)

def analyze_ui_and_value_changes(frames: List[Tuple[int, np.ndarray]], video_meta: VideoMeta) -> UIAndValueChanges:
    """分析UI元素与数值变化：OCR识别、碰撞检测、数值卡点"""
    return ocr_analyzer.analyze_ui(frames, video_meta)
