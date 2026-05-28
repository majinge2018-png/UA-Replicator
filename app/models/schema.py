from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Tuple
from enum import Enum

class MarketingSegmentType(str, Enum):
    HOOK = "hook"
    GAMEPLAY = "gameplay"
    CTA = "cta"

class ElementColorType(str, Enum):
    GREEN_POSITIVE = "Green_Positive"
    RED_NEGATIVE = "Red_Negative"
    NEUTRAL = "Neutral"

class VideoMeta(BaseModel):
    total_frames: int = Field(description="视频总帧数")
    fps: int = Field(description="视频帧率")
    duration_sec: float = Field(description="视频时长(秒)")
    width: int = Field(description="视频宽度")
    height: int = Field(description="视频高度")

class MarketingSegment(BaseModel):
    frame_range: Tuple[int, int] = Field(description="帧范围[开始, 结束]")
    semantic_type: str = Field(description="语义类型")
    confidence: float = Field(description="识别置信度", ge=0, le=1)
    type: MarketingSegmentType = Field(description="片段类型(Hook/Gameplay/CTA)")

class MarketingStructure(BaseModel):
    hook_segment: MarketingSegment = Field(description="钩子区域")
    gameplay_segment: MarketingSegment = Field(description="玩法区域")
    cta_segment: MarketingSegment = Field(description="落版区域")

class CameraMovement(BaseModel):
    frame_range: Tuple[int, int] = Field(description="帧范围")
    type: str = Field(description="运动类型")
    speed_px_per_frame: float = Field(description="每帧像素速度")

class InteractiveElement(BaseModel):
    id: str = Field(description="元素ID")
    spawn_frame: int = Field(description="出现帧")
    despawn_frame: Optional[int] = Field(None, description="消失帧")
    path: List[Tuple[int, int]] = Field(description="运动轨迹坐标数组")
    scale_multiplier_curve: Optional[List[Tuple[int, float]]] = Field(None, description="缩放曲线")

class PhysicsAndTrajectories(BaseModel):
    camera_movement: List[CameraMovement] = Field(default_factory=list, description="镜头运动数据")
    interactive_elements: List[InteractiveElement] = Field(default_factory=list, description="交互元素轨迹")

class OCRMilestone(BaseModel):
    frame: int = Field(description="触发帧")
    element: str = Field(description="元素名称")
    raw_text: str = Field(description="原始识别文本")
    parsed_value: Optional[str] = Field(None, description="解析后的值")
    color_type: ElementColorType = Field(description="颜色类型")
    bbox: Tuple[int, int, int, int] = Field(description="边界框[x1, y1, x2, y2]")

class UIAndValueChanges(BaseModel):
    ocr_milestones: List[OCRMilestone] = Field(default_factory=list, description="OCR识别结果")
    ui_elements: List[Dict] = Field(default_factory=list, description="UI元素列表")

class VideoAnalysisResult(BaseModel):
    """第一阶段视频结构化分析完整输出"""
    video_meta: VideoMeta = Field(description="视频元数据")
    marketing_structure: MarketingStructure = Field(description="营销结构划分")
    physics_and_trajectories: PhysicsAndTrajectories = Field(description="物理轨迹数据")
    ui_and_value_changes: UIAndValueChanges = Field(description="UI数值变化数据")
    analysis_time_cost: float = Field(description="分析耗时(秒)")

class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class TaskInfo(BaseModel):
    task_id: str = Field(description="任务ID")
    status: TaskStatus = Field(description="任务状态")
    progress: float = Field(description="进度0-100", ge=0, le=100)
    message: str = Field(description="状态信息")
    created_at: float = Field(description="创建时间戳")
    updated_at: float = Field(description="更新时间戳")
    input_video: Optional[str] = Field(None, description="输入视频路径")
    output_video: Optional[str] = Field(None, description="输出视频路径")
    error_msg: Optional[str] = Field(None, description="错误信息")
