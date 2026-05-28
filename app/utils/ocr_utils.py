import cv2
import numpy as np
from typing import List, Dict, Optional, Tuple
from loguru import logger

# 尝试导入PaddleOCR，如果失败则使用模拟模式
try:
    from paddleocr import PaddleOCR
    PADDLE_OCR_AVAILABLE = True
except ImportError:
    PaddleOCR = None
    PADDLE_OCR_AVAILABLE = False
    logger.info("PaddleOCR未安装，将使用模拟模式")

# 初始化OCR实例（全局单例，避免重复加载模型）
ocr = None
if PADDLE_OCR_AVAILABLE:
    try:
        ocr = PaddleOCR(
            use_angle_cls=True,
            lang="ch",
            show_log=False,
            use_gpu=True  # 有GPU时自动启用
        )
        logger.info("PaddleOCR初始化成功")
    except Exception as e:
        logger.warning(f"PaddleOCR初始化失败，将使用模拟模式: {str(e)}")
        ocr = None


def detect_text(image: np.ndarray, confidence_threshold: float = 0.8) -> List[Dict]:
    """
    检测图片中的文字
    :param image: OpenCV格式图片(BGR)
    :param confidence_threshold: 置信度阈值，低于此值的结果会被过滤
    :return: 识别结果列表，每个元素包含text、confidence、bbox
    """
    if not PADDLE_OCR_AVAILABLE or ocr is None:
        logger.warning("PaddleOCR不可用，返回模拟识别结果")
        # 返回模拟结果
        height, width = image.shape[:2]
        if width > height * 2:
            # 横向区域，可能是数字或文字
            return [{"text": "X2", "confidence": 0.95, "bbox": (0, 0, width, height), "bbox_points": [[0, 0], [width, 0], [width, height], [0, height]]}]
        return []
    
    try:
        # PaddleOCR默认接收RGB格式
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        result = ocr.ocr(image_rgb, cls=True)
        
        if not result or not result[0]:
            return []
        
        text_results = []
        for line in result[0]:
            bbox_points = line[0]  # 四个角点坐标 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
            text = line[1][0]
            confidence = line[1][1]
            
            if confidence < confidence_threshold:
                continue
            
            # 转换为矩形bbox [x1, y1, x2, y2]
            x_coords = [p[0] for p in bbox_points]
            y_coords = [p[1] for p in bbox_points]
            x1, y1 = int(min(x_coords)), int(min(y_coords))
            x2, y2 = int(max(x_coords)), int(max(y_coords))
            
            text_results.append({
                "text": text.strip(),
                "confidence": confidence,
                "bbox": (x1, y1, x2, y2),
                "bbox_points": bbox_points
            })
        
        logger.debug(f"识别到 {len(text_results)} 个文字区域")
        return text_results
        
    except Exception as e:
        logger.error(f"OCR识别异常: {str(e)}")
        return []


def parse_number_from_text(text: str) -> Optional[float]:
    """
    从文本中提取数字，支持常见格式：
    - 纯数字："123" → 123
    - 倍数格式："X2"、"×10" → 2、10
    - 百分比："50%" → 50
    - 带中文："100万" → 1000000
    """
    import re
    
    if not text:
        return None
    
    # 去除空格和特殊字符
    text = text.replace(" ", "").replace(" ", "")
    
    # 匹配倍数格式
    match = re.search(r'[xX×](\d+\.?\d*)', text)
    if match:
        return float(match.group(1))
    
    # 匹配百分比
    match = re.search(r'(\d+\.?\d*)%', text)
    if match:
        return float(match.group(1))
    
    # 匹配带单位的数字
    units = {
        "万": 10000,
        "w": 10000,
        "千": 1000,
        "k": 1000,
        "m": 1000000,
        "百万": 1000000
    }
    
    for unit, multiplier in units.items():
        if unit in text.lower():
            match = re.search(r'(\d+\.?\d*)' + unit, text.lower())
            if match:
                return float(match.group(1)) * multiplier
    
    # 匹配普通数字
    match = re.search(r'(\d+\.?\d*)', text)
    if match:
        return float(match.group(1))
    
    return None


def get_text_color_type(image: np.ndarray, bbox: Tuple[int, int, int, int]) -> str:
    """
    判断文字颜色类型（绿/红/其他）
    :param image: 原图
    :param bbox: 文字区域[x1, y1, x2, y2]
    :return: "Green_Positive" / "Red_Negative" / "Neutral"
    """
    try:
        x1, y1, x2, y2 = bbox
        roi = image[y1:y2, x1:x2]
        
        if roi.size == 0:
            return "Neutral"
        
        # 转换为HSV颜色空间
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        
        # 绿色范围
        lower_green = np.array([35, 43, 46])
        upper_green = np.array([77, 255, 255])
        green_mask = cv2.inRange(hsv, lower_green, upper_green)
        green_ratio = np.sum(green_mask > 0) / green_mask.size
        
        # 红色范围（红色有两个区间）
        lower_red1 = np.array([0, 43, 46])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([156, 43, 46])
        upper_red2 = np.array([180, 255, 255])
        red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        red_ratio = np.sum(red_mask > 0) / red_mask.size
        
        # 判断主色调
        if green_ratio > 0.3 and green_ratio > red_ratio:
            return "Green_Positive"
        elif red_ratio > 0.3 and red_ratio > green_ratio:
            return "Red_Negative"
        else:
            return "Neutral"
            
    except Exception as e:
        logger.error(f"颜色识别异常: {str(e)}")
        return "Neutral"


def extract_ui_elements(image: np.ndarray) -> List[Dict]:
    """
    提取UI元素（按钮、弹窗、数字门等）
    """
    # TODO: 实现UI元素检测逻辑
    return []