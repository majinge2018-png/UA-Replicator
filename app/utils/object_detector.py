import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from loguru import logger
from ultralytics import YOLO

# 全局模型实例（延迟加载）
_yolo_model = None

def get_yolo_model() -> YOLO:
    """获取YOLO模型单例，延迟加载"""
    global _yolo_model
    if _yolo_model is None:
        try:
            # 加载预训练的YOLOv8n模型，适合快速检测
            _yolo_model = YOLO("yolov8n.pt")
            logger.info("YOLO模型加载成功")
        except Exception as e:
            logger.error(f"YOLO模型加载失败: {str(e)}，使用模拟检测")
            _yolo_model = None
    return _yolo_model

def detect_objects(image: np.ndarray, confidence_threshold: float = 0.5) -> List[Dict]:
    """
    检测图片中的物体
    :param image: OpenCV格式图片(BGR)
    :param confidence_threshold: 置信度阈值
    :return: 检测结果列表，包含bbox、class、confidence
    """
    model = get_yolo_model()
    if model is None:
        # 模型加载失败时返回空结果或模拟结果
        logger.warning("YOLO模型不可用，返回空检测结果")
        return []
    
    try:
        # 推理
        results = model(image, conf=confidence_threshold, verbose=False)
        
        detections = []
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                cls = int(box.cls[0].cpu().numpy())
                conf = float(box.conf[0].cpu().numpy())
                class_name = model.names[cls]
                
                detections.append({
                    "bbox": (int(x1), int(y1), int(x2), int(y2)),
                    "class": class_name,
                    "class_id": cls,
                    "confidence": conf
                })
        
        logger.debug(f"检测到 {len(detections)} 个物体")
        return detections
        
    except Exception as e:
        logger.error(f"物体检测异常: {str(e)}")
        return []

def detect_hands(image: np.ndarray, confidence_threshold: float = 0.5) -> List[Dict]:
    """
    检测图片中的手势/人手（买量视频中常见的指引手势）
    :param image: OpenCV格式图片(BGR)
    :param confidence_threshold: 置信度阈值
    :return: 手部检测结果
    """
    # TODO: 后续训练专门的手势检测模型，当前复用通用检测过滤出person类并结合手部区域判断
    detections = detect_objects(image, confidence_threshold)
    hands = []
    
    for det in detections:
        if det["class"] == "person":
            # 简单的手部区域提取（后续优化）
            x1, y1, x2, y2 = det["bbox"]
            # 假设人手在人物区域的下半部分/右半部分（常见引导手势位置）
            hand_x1 = int(x1 + (x2 - x1) * 0.6)
            hand_y1 = int(y1 + (y2 - y1) * 0.5)
            hand_bbox = (hand_x1, hand_y1, x2, y2)
            
            hands.append({
                "bbox": hand_bbox,
                "confidence": det["confidence"] * 0.8,
                "person_bbox": det["bbox"]
            })
    
    logger.debug(f"检测到 {len(hands)} 个手势区域")
    return hands

def track_object(frames: List[Tuple[int, np.ndarray]], initial_bbox: Tuple[int, int, int, int]) -> List[Tuple[int, Tuple[int, int]]]:
    """
    跟踪物体在多帧中的位置
    :param frames: 帧列表 [(frame_idx, frame), ...]
    :param initial_bbox: 初始帧的物体bbox [x1, y1, x2, y2]
    :return: 物体中心坐标轨迹 [(frame_idx, (x, y)), ...]
    """
    if not frames:
        return []
    
    # 初始化KCF跟踪器
    tracker = cv2.TrackerKCF_create()
    first_frame = frames[0][1]
    
    # 转换bbox格式为 (x, y, w, h)
    x1, y1, x2, y2 = initial_bbox
    bbox = (x1, y1, x2 - x1, y2 - y1)
    
    try:
        tracker.init(first_frame, bbox)
    except Exception as e:
        logger.error(f"跟踪器初始化失败: {str(e)}")
        return []
    
    trajectory = []
    # 添加第一帧的中心点
    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2
    trajectory.append((frames[0][0], (center_x, center_y)))
    
    # 跟踪后续帧
    for frame_idx, frame in frames[1:]:
        try:
            success, bbox = tracker.update(frame)
            if success:
                x, y, w, h = bbox
                center_x = int(x + w / 2)
                center_y = int(y + h / 2)
                trajectory.append((frame_idx, (center_x, center_y)))
            else:
                logger.debug(f"帧 {frame_idx} 跟踪失败")
                # 跟踪失败时使用上一帧的位置
                if trajectory:
                    trajectory.append((frame_idx, trajectory[-1][1]))
        except Exception as e:
            logger.error(f"帧 {frame_idx} 跟踪异常: {str(e)}")
            if trajectory:
                trajectory.append((frame_idx, trajectory[-1][1]))
    
    logger.debug(f"物体跟踪完成，共 {len(trajectory)} 个点")
    return trajectory
