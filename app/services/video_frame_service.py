import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict
import os
import json
from datetime import datetime

from app.models.schema import VideoMeta, MarketingStructure, MarketingSegment, MarketingSegmentType
from app.utils.file_utils import save_frame, get_video_info, generate_temp_path

class VideoFrameService:
    """视频帧处理服务"""
    
    def __init__(self):
        self.frame_cache = {}
    
    def get_video_metadata(self, video_path: str) -> VideoMeta:
        """获取视频元数据"""
        info = get_video_info(video_path)
        return VideoMeta(
            total_frames=info["total_frames"],
            fps=info["fps"],
            duration_sec=info["duration_sec"],
            width=info["width"],
            height=info["height"]
        )
    
    def extract_frames_at_interval(self, video_path: str, frames_per_second: int = 5) -> List[Tuple[int, np.ndarray]]:
        """
        按时间间隔抽取视频帧
        :param video_path: 视频文件路径
        :param frames_per_second: 每秒抽取帧数，默认5帧
        :return: 列表 [(frame_index, frame_array), ...]
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        sample_interval = int(fps / frames_per_second)
        if sample_interval < 1:
            sample_interval = 1
        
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
    
    def extract_key_frames(self, video_path: str) -> Dict[str, Tuple[int, np.ndarray]]:
        """
        抽取关键帧：首帧、中间帧、末帧
        :return: {"first": (idx, frame), "middle": (idx, frame), "last": (idx, frame)}
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        key_frames = {}
        
        # 首帧
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
        if ret:
            key_frames["first"] = (0, frame)
        
        # 中间帧
        middle_frame = total_frames // 2
        cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame)
        ret, frame = cap.read()
        if ret:
            key_frames["middle"] = (middle_frame, frame)
        
        # 末帧
        cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames - 1)
        ret, frame = cap.read()
        if ret:
            key_frames["last"] = (total_frames - 1, frame)
        
        cap.release()
        return key_frames
    
    def detect_scene_changes(self, frames: List[Tuple[int, np.ndarray]], threshold: float = 30.0) -> List[int]:
        """
        检测场景变化点
        :param frames: 帧列表
        :param threshold: 差异阈值
        :return: 场景变化发生的帧索引列表
        """
        if len(frames) < 2:
            return []
        
        scene_changes = []
        
        for i in range(1, len(frames)):
            prev_frame = cv2.cvtColor(frames[i-1][1], cv2.COLOR_BGR2GRAY)
            curr_frame = cv2.cvtColor(frames[i][1], cv2.COLOR_BGR2GRAY)
            
            # 计算帧差异
            diff = cv2.absdiff(prev_frame, curr_frame)
            mean_diff = np.mean(diff)
            
            if mean_diff > threshold:
                scene_changes.append(frames[i][0])
        
        return scene_changes
    
    def analyze_frame_activity(self, frames: List[Tuple[int, np.ndarray]]) -> List[Tuple[int, float]]:
        """
        分析每帧的活动程度（像素变化率）
        :return: 列表 [(frame_idx, activity_score), ...]
        """
        activity_scores = []
        
        for frame_idx, frame in frames:
            # 使用拉普拉斯算子计算清晰度（作为活动程度指标）
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            activity = np.var(laplacian)
            activity_scores.append((frame_idx, activity))
        
        return activity_scores
    
    def estimate_marketing_structure(self, video_meta: VideoMeta, frames: List[Tuple[int, np.ndarray]]) -> MarketingStructure:
        """
        基于帧活动程度估计营销结构
        :return: 营销结构划分（Hook/Loop/CTA）
        """
        total_frames = video_meta.total_frames
        
        # 分析帧活动程度
        activity_scores = self.analyze_frame_activity(frames)
        
        if not activity_scores:
            # 默认划分
            hook_end = int(total_frames * 0.33)
            gameplay_end = int(total_frames * 0.83)
            return self._create_default_structure(total_frames, hook_end, gameplay_end)
        
        # 找到高活动区域（Hook区域特征）
        sorted_by_activity = sorted(activity_scores, key=lambda x: x[1], reverse=True)
        top_activities = sorted_by_activity[:int(len(activity_scores) * 0.2)]
        
        # 高活动帧的位置分布
        high_activity_indices = [idx for idx, _ in top_activities]
        early_high_activity = sum(1 for idx in high_activity_indices if idx < total_frames * 0.3)
        
        # 确定Hook结束位置
        if early_high_activity > len(top_activities) * 0.6:
            # 早期高活动，Hook可能较短
            hook_end = int(total_frames * 0.25)
        else:
            hook_end = int(total_frames * 0.35)
        
        # 确定CTA开始位置（通常在最后15-20%）
        cta_start = int(total_frames * 0.85)
        
        return MarketingStructure(
            hook_segment=MarketingSegment(
                frame_range=(0, hook_end),
                semantic_type="High_Activity_Opening",
                confidence=0.75,
                type=MarketingSegmentType.HOOK
            ),
            gameplay_segment=MarketingSegment(
                frame_range=(hook_end + 1, cta_start - 1),
                semantic_type="Gameplay_Loop",
                confidence=0.70,
                type=MarketingSegmentType.GAMEPLAY
            ),
            cta_segment=MarketingSegment(
                frame_range=(cta_start, total_frames - 1),
                semantic_type="CTA_Ending",
                confidence=0.80,
                type=MarketingSegmentType.CTA
            )
        )
    
    def _create_default_structure(self, total_frames: int, hook_end: int, gameplay_end: int) -> MarketingStructure:
        """创建默认营销结构"""
        return MarketingStructure(
            hook_segment=MarketingSegment(
                frame_range=(0, hook_end),
                semantic_type="Castle_Under_Attack",
                confidence=0.60,
                type=MarketingSegmentType.HOOK
            ),
            gameplay_segment=MarketingSegment(
                frame_range=(hook_end + 1, gameplay_end),
                semantic_type="Multiplier_Gate_Runner",
                confidence=0.55,
                type=MarketingSegmentType.GAMEPLAY
            ),
            cta_segment=MarketingSegment(
                frame_range=(gameplay_end + 1, total_frames - 1),
                semantic_type="Player_Defeated_Popup",
                confidence=0.65,
                type=MarketingSegmentType.CTA
            )
        )
    
    def save_analysis_result(self, video_path: str, frames: List[Tuple[int, np.ndarray]], 
                           output_dir: str) -> str:
        """
        保存分析结果到文件
        :param video_path: 原始视频路径
        :param frames: 抽取的帧列表
        :param output_dir: 输出目录
        :return: 结果JSON文件路径
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存关键帧图片
        key_frames = self.extract_key_frames(video_path)
        key_frame_paths = {}
        for key, (idx, frame) in key_frames.items():
            frame_path = os.path.join(output_dir, f"keyframe_{key}_{idx}.png")
            save_frame(frame, frame_path)
            key_frame_paths[key] = frame_path
        
        # 保存部分采样帧
        sample_frames_dir = os.path.join(output_dir, "sample_frames")
        os.makedirs(sample_frames_dir, exist_ok=True)
        sample_frame_paths = []
        
        # 均匀选取10帧保存
        step = max(1, len(frames) // 10)
        for i in range(0, len(frames), step):
            idx, frame = frames[i]
            frame_path = os.path.join(sample_frames_dir, f"frame_{idx}.png")
            save_frame(frame, frame_path)
            sample_frame_paths.append(frame_path)
        
        # 生成结果JSON
        result = {
            "video_path": video_path,
            "analysis_time": datetime.now().isoformat(),
            "total_frames_extracted": len(frames),
            "key_frames": key_frame_paths,
            "sample_frames": sample_frame_paths,
            "scene_changes": self.detect_scene_changes(frames)
        }
        
        json_path = os.path.join(output_dir, "analysis_result.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        return json_path

# 全局实例
video_frame_service = VideoFrameService()