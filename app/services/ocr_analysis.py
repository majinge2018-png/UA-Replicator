import cv2
import numpy as np
from typing import List, Tuple, Dict, Optional
import time

from app.models.schema import UIAndValueChanges, OCRMilestone, ElementColorType
from app.utils.ocr_utils import detect_text

def log_info(message: str):
    """简单日志函数"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: {message}")

class OCRAnalyzer:
    """OCR分析器：UI元素检测、数值识别、碰撞检测"""
    
    def __init__(self):
        # 预定义的UI元素模板
        self.ui_element_patterns = {
            "Gate": {"color_ranges": [(0, 0, 100), (50, 50, 255)], "aspect_ratio": (0.5, 2.0)},
            "Button": {"color_ranges": [(0, 100, 0), (50, 255, 50)], "aspect_ratio": (0.5, 3.0)},
            "Banner": {"color_ranges": [(100, 0, 0), (255, 50, 50)], "aspect_ratio": (2.0, 10.0)},
            "Popup": {"color_ranges": [(200, 200, 200), (255, 255, 255)], "aspect_ratio": (0.5, 2.0)}
        }
    
    def detect_ui_elements(self, frame: np.ndarray) -> List[Dict]:
        """
        检测UI元素
        :param frame: 单帧图像
        :return: UI元素列表
        """
        elements = []
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 使用边缘检测找到UI元素
        edges = cv2.Canny(gray, 50, 150)
        
        # 寻找轮廓
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # 过滤太小的元素
            if w < 10 or h < 10:
                continue
            
            # 过滤太大的元素（可能是背景）
            if w > frame.shape[1] * 0.8 or h > frame.shape[0] * 0.8:
                continue
            
            # 计算宽高比
            aspect_ratio = w / h
            
            # 判断元素类型
            element_type = self._classify_ui_element(frame, x, y, w, h, aspect_ratio)
            
            elements.append({
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "type": element_type,
                "bbox": (x, y, x + w, y + h)
            })
        
        return elements
    
    def _classify_ui_element(self, frame: np.ndarray, x: int, y: int, w: int, h: int, aspect_ratio: float) -> str:
        """分类UI元素类型"""
        # 获取区域内的平均颜色
        roi = frame[y:y+h, x:x+w]
        avg_color = np.mean(roi, axis=(0, 1))
        
        # 根据颜色和宽高比判断类型
        if aspect_ratio > 2.0:
            # 横幅类
            if avg_color[2] > avg_color[0] and avg_color[2] > avg_color[1]:
                return "Score_Banner"
            return "Banner"
        elif aspect_ratio < 0.7:
            return "Vertical_Button"
        elif avg_color[1] > avg_color[0] and avg_color[1] > avg_color[2]:
            return "Button_Green"
        elif avg_color[0] > avg_color[1] and avg_color[0] > avg_color[2]:
            return "Button_Red"
        elif w > 50 and h > 50:
            return "Popup"
        else:
            return "Unknown"
    
    def extract_text_regions(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        提取可能包含文字的区域
        :param frame: 单帧图像
        :return: 文字区域边界框列表
        """
        text_regions = []
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 使用自适应阈值进行二值化
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # 寻找轮廓
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # 过滤条件
            if w < 8 or h < 8:
                continue
            if w > frame.shape[1] * 0.5 or h > frame.shape[0] * 0.3:
                continue
            
            # 宽高比过滤（文字通常是横向或接近正方形）
            aspect_ratio = w / h
            if aspect_ratio > 10 or aspect_ratio < 0.1:
                continue
            
            text_regions.append((x, y, x + w, y + h))
        
        return text_regions
    
    def analyze_color_type(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> ElementColorType:
        """
        分析区域的颜色类型（正/负/中性）
        :param frame: 图像
        :param bbox: 边界框
        :return: 颜色类型
        """
        x1, y1, x2, y2 = bbox
        roi = frame[y1:y2, x1:x2]
        
        # 转换为HSV
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        
        # 计算平均H值
        avg_hue = np.mean(hsv[:, :, 0])
        
        # 判断颜色类型
        # 绿色区域：H约为40-80
        if 40 < avg_hue < 80:
            return ElementColorType.GREEN_POSITIVE
        # 红色区域：H约为0-10或170-180
        elif avg_hue < 10 or avg_hue > 170:
            return ElementColorType.RED_NEGATIVE
        else:
            return ElementColorType.NEUTRAL
    
    def parse_text_value(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> Optional[str]:
        """
        解析区域内的文字/数值
        :param frame: 图像
        :param bbox: 边界框
        :return: 解析出的文本值
        """
        x1, y1, x2, y2 = bbox
        roi = frame[y1:y2, x1:x2]
        
        # 使用PaddleOCR进行实际文字识别
        ocr_results = detect_text(roi)
        
        if not ocr_results:
            return None
        
        # 返回置信度最高的识别结果
        best_result = max(ocr_results, key=lambda x: x["confidence"])
        return best_result["text"]
    
    def detect_value_changes(self, frames: List[Tuple[int, np.ndarray]], threshold: int = 30) -> List[OCRMilestone]:
        """
        检测数值变化关键点
        :param frames: 帧列表
        :param threshold: 检测阈值（帧间隔）
        :return: OCR里程碑列表
        """
        milestones = []
        prev_elements = {}
        
        for frame_idx, frame in frames:
            # 每N帧检测一次
            if frame_idx % threshold != 0:
                continue
            
            # 检测当前帧的UI元素
            current_elements = self.detect_ui_elements(frame)
            text_regions = self.extract_text_regions(frame)
            
            # 分析每个文字区域
            for bbox in text_regions:
                color_type = self.analyze_color_type(frame, bbox)
                parsed_value = self.parse_text_value(frame, bbox)
                
                if parsed_value:
                    # 判断是否是新出现的数值
                    is_new = True
                    for prev_elem in prev_elements.values():
                        if self._bbox_overlap(bbox, prev_elem["bbox"]) > 0.5:
                            is_new = False
                            break
                    
                    if is_new:
                        element_type = self._classify_bbox(bbox, frame.shape)
                        
                        milestone = OCRMilestone(
                            frame=frame_idx,
                            element=element_type,
                            raw_text=parsed_value,
                            parsed_value=parsed_value,
                            color_type=color_type,
                            bbox=bbox
                        )
                        milestones.append(milestone)
            
            # 更新上一帧元素记录
            prev_elements = {i: {"bbox": elem["bbox"]} for i, elem in enumerate(current_elements)}
        
        return milestones
    
    def _bbox_overlap(self, bbox1: Tuple[int, int, int, int], bbox2: Tuple[int, int, int, int]) -> float:
        """计算两个边界框的重叠度"""
        x1, y1, x2, y2 = bbox1
        a1, b1, a2, b2 = bbox2
        
        # 计算交集
        inter_x1 = max(x1, a1)
        inter_y1 = max(y1, b1)
        inter_x2 = min(x2, a2)
        inter_y2 = min(y2, b2)
        
        if inter_x1 >= inter_x2 or inter_y1 >= inter_y2:
            return 0.0
        
        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
        area1 = (x2 - x1) * (y2 - y1)
        
        return inter_area / area1
    
    def _classify_bbox(self, bbox: Tuple[int, int, int, int], frame_shape: Tuple[int, int]) -> str:
        """根据位置分类边界框"""
        x1, y1, x2, y2 = bbox
        height, width = frame_shape[:2]
        
        # 判断位置区域
        if y1 < height * 0.2:
            return "Top_Banner"
        elif y2 > height * 0.8:
            return "Bottom_Banner"
        elif x1 < width * 0.2:
            return "Left_Panel"
        elif x2 > width * 0.8:
            return "Right_Panel"
        elif (x2 - x1) > width * 0.3:
            return "Center_Banner"
        else:
            return "Gate" if (x2 - x1) < (y2 - y1) else "Button"
    
    def analyze_ui(self, frames: List[Tuple[int, np.ndarray]], video_meta) -> UIAndValueChanges:
        """
        完整UI分析流程
        :param frames: 帧列表
        :param video_meta: 视频元数据
        :return: UI数值变化数据
        """
        log_info("开始UI与数值分析")
        
        # 检测数值变化关键点
        ocr_milestones = self.detect_value_changes(frames)
        
        # 收集所有UI元素
        all_ui_elements = []
        for frame_idx, frame in frames:
            if frame_idx % 30 == 0:  # 每30帧采样一次
                elements = self.detect_ui_elements(frame)
                for elem in elements:
                    all_ui_elements.append({
                        "frame": frame_idx,
                        "type": elem["type"],
                        "bbox": elem["bbox"]
                    })
        
        log_info(f"UI分析完成：{len(ocr_milestones)}个数值里程碑，{len(all_ui_elements)}个UI元素")
        
        return UIAndValueChanges(
            ocr_milestones=ocr_milestones,
            ui_elements=all_ui_elements
        )

# 全局实例
ocr_analyzer = OCRAnalyzer()