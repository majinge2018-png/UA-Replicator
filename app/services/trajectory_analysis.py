import cv2
import numpy as np
from typing import List, Tuple, Dict, Optional
import time

from app.models.schema import PhysicsAndTrajectories, CameraMovement, InteractiveElement

def log_info(message: str):
    """简单日志函数"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: {message}")

class TrajectoryAnalyzer:
    """轨迹分析器：光流计算、物体追踪、运动轨迹提取"""
    
    def __init__(self):
        self.feature_params = dict(
            maxCorners=100,
            qualityLevel=0.3,
            minDistance=7,
            blockSize=7
        )
        
        self.lk_params = dict(
            winSize=(15, 15),
            maxLevel=2,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03)
        )
    
    def calculate_optical_flow(self, frames: List[Tuple[int, np.ndarray]]) -> List[Dict]:
        """
        计算光流（金字塔卢卡斯-金德光流算法）
        :param frames: 帧列表 [(frame_idx, frame), ...]
        :return: 光流数据列表，每帧包含特征点和位移
        """
        if len(frames) < 2:
            return []
        
        flow_data = []
        prev_gray = cv2.cvtColor(frames[0][1], cv2.COLOR_BGR2GRAY)
        prev_points = cv2.goodFeaturesToTrack(prev_gray, mask=None, **self.feature_params)
        
        for i in range(1, len(frames)):
            curr_frame = frames[i][1]
            curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
            
            if prev_points is not None:
                curr_points, status, err = cv2.calcOpticalFlowPyrLK(
                    prev_gray, curr_gray, prev_points, None, **self.lk_params
                )
                
                # 只保留成功追踪的点
                if curr_points is not None:
                    good_new = curr_points[status == 1]
                    good_old = prev_points[status == 1]
                    
                    # 计算平均位移
                    if len(good_new) > 0:
                        dx = np.mean(good_new[:, 0] - good_old[:, 0])
                        dy = np.mean(good_new[:, 1] - good_old[:, 1])
                        
                        flow_data.append({
                            "frame_idx": frames[i][0],
                            "displacement": (float(dx), float(dy)),
                            "num_points": len(good_new),
                            "features": [
                                {"old": (float(old[0]), float(old[1])),
                                 "new": (float(new[0]), float(new[1]))}
                                for old, new in zip(good_old, good_new)
                            ]
                        })
                
                prev_points = good_new.reshape(-1, 1, 2) if len(good_new) > 0 else None
            
            prev_gray = curr_gray
        
        return flow_data
    
    def analyze_camera_movement(self, flow_data: List[Dict], video_fps: int) -> List[CameraMovement]:
        """
        分析镜头运动类型和速度
        :param flow_data: 光流数据
        :param video_fps: 视频帧率
        :return: 镜头运动列表
        """
        if not flow_data:
            return []
        
        movements = []
        current_movement = None
        movement_start = 0
        
        for data in flow_data:
            dx, dy = data["displacement"]
            frame_idx = data["frame_idx"]
            
            # 判断运动类型
            movement_type = self._classify_movement(dx, dy)
            
            if current_movement is None:
                current_movement = movement_type
                movement_start = frame_idx
            elif movement_type != current_movement:
                # 结束当前运动段
                movements.append(CameraMovement(
                    frame_range=(movement_start, frame_idx - 1),
                    type=current_movement,
                    speed_px_per_frame=self._calculate_speed(flow_data, movement_start, frame_idx - 1)
                ))
                current_movement = movement_type
                movement_start = frame_idx
        
        # 处理最后一段
        if current_movement is not None and movement_start < flow_data[-1]["frame_idx"]:
            movements.append(CameraMovement(
                frame_range=(movement_start, flow_data[-1]["frame_idx"]),
                type=current_movement,
                speed_px_per_frame=self._calculate_speed(flow_data, movement_start, flow_data[-1]["frame_idx"])
            ))
        
        return movements
    
    def _classify_movement(self, dx: float, dy: float) -> str:
        """根据位移向量分类运动类型"""
        threshold = 0.5
        
        if abs(dy) > abs(dx) and dy < -threshold:
            return "Scroll_Y_Negative"  # 向上滚动
        elif abs(dy) > abs(dx) and dy > threshold:
            return "Scroll_Y_Positive"  # 向下滚动
        elif abs(dx) > abs(dy) and dx < -threshold:
            return "Scroll_X_Negative"  # 向左滚动
        elif abs(dx) > abs(dy) and dx > threshold:
            return "Scroll_X_Positive"  # 向右滚动
        else:
            return "Static"  # 静止
    
    def _calculate_speed(self, flow_data: List[Dict], start_frame: int, end_frame: int) -> float:
        """计算平均速度"""
        relevant_data = [d for d in flow_data if start_frame <= d["frame_idx"] <= end_frame]
        if not relevant_data:
            return 0.0
        
        total_distance = sum(np.sqrt(d["displacement"][0]**2 + d["displacement"][1]**2) 
                            for d in relevant_data)
        return float(total_distance / len(relevant_data))
    
    def detect_interactive_elements(self, frames: List[Tuple[int, np.ndarray]]) -> List[InteractiveElement]:
        """
        检测交互元素（手势、按钮等）
        :param frames: 帧列表
        :return: 交互元素列表
        """
        elements = []
        
        # 简单的颜色检测：寻找明亮的手势指示器（通常是白色/黄色高亮）
        for frame_idx, frame in frames:
            # 转换为HSV空间检测高亮区域
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # 检测白色/黄色高亮区域
            lower_yellow = np.array([20, 100, 100])
            upper_yellow = np.array([40, 255, 255])
            mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
            
            # 寻找轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if 500 < area < 5000:  # 过滤太小或太大的区域
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # 检查是否已追踪此元素
                    existing_element = None
                    for elem in elements:
                        if abs(elem.path[-1][0] - (x + w//2)) < 50 and abs(elem.path[-1][1] - (y + h//2)) < 50:
                            existing_element = elem
                            break
                    
                    center_x, center_y = x + w // 2, y + h // 2
                    
                    if existing_element:
                        existing_element.path.append((center_x, center_y))
                    else:
                        # 新建元素
                        element = InteractiveElement(
                            id=f"interactive_{len(elements) + 1}",
                            spawn_frame=frame_idx,
                            path=[(center_x, center_y)]
                        )
                        elements.append(element)
        
        # 设置消失帧
        for elem in elements:
            elem.despawn_frame = frames[-1][0] if elem.path else None
        
        return elements
    
    def extract_object_trajectories(self, frames: List[Tuple[int, np.ndarray]], 
                                   target_size_range: Tuple[int, int] = (20, 200)) -> List[InteractiveElement]:
        """
        提取物体运动轨迹
        :param frames: 帧列表
        :param target_size_range: 目标物体尺寸范围（像素）
        :return: 物体轨迹列表
        """
        trajectories = []
        tracked_objects = {}  # obj_id -> [(frame_idx, x, y)]
        
        for frame_idx, frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # 使用简单的背景减除检测运动物体
            if frame_idx == 0:
                bg = gray.copy().astype(float)
            
            # 更新背景模型
            bg = 0.95 * bg + 0.05 * gray.astype(float)
            fg_mask = cv2.absdiff(gray, bg.astype(np.uint8))
            _, fg_mask = cv2.threshold(fg_mask, 25, 255, cv2.THRESH_BINARY)
            
            # 寻找运动物体轮廓
            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            current_objects = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if target_size_range[0] < area < target_size_range[1]:
                    x, y, w, h = cv2.boundingRect(contour)
                    center_x, center_y = x + w // 2, y + h // 2
                    current_objects.append((center_x, center_y, w * h))
            
            # 匹配追踪
            for obj_id, track in list(tracked_objects.items()):
                last_x, last_y = track[-1][1], track[-1][2]
                matched = False
                
                for i, (cx, cy, _) in enumerate(current_objects):
                    dist = np.sqrt((cx - last_x)**2 + (cy - last_y)**2)
                    if dist < 50:  # 距离阈值内视为同一物体
                        track.append((frame_idx, cx, cy))
                        current_objects.pop(i)
                        matched = True
                        break
                
                if not matched:
                    # 物体消失，完成追踪
                    trajectory = self._create_trajectory_from_track(obj_id, track)
                    if trajectory:
                        trajectories.append(trajectory)
                    del tracked_objects[obj_id]
            
            # 新增物体
            for cx, cy, area in current_objects:
                obj_id = f"object_{len(tracked_objects) + 1}"
                tracked_objects[obj_id] = [(frame_idx, cx, cy)]
        
        # 完成剩余追踪
        for obj_id, track in tracked_objects.items():
            trajectory = self._create_trajectory_from_track(obj_id, track)
            if trajectory:
                trajectories.append(trajectory)
        
        return trajectories
    
    def _create_trajectory_from_track(self, obj_id: str, track: List[Tuple[int, int, int]]) -> Optional[InteractiveElement]:
        """从追踪数据创建轨迹对象"""
        if len(track) < 2:
            return None
        
        path = [(x, y) for _, x, y in track]
        spawn_frame = track[0][0]
        despawn_frame = track[-1][0]
        
        # 计算缩放曲线（基于物体大小变化）
        # 简化处理：假设大小不变
        scale_curve = [(spawn_frame, 1.0), (despawn_frame, 1.0)]
        
        return InteractiveElement(
            id=obj_id,
            spawn_frame=spawn_frame,
            despawn_frame=despawn_frame,
            path=path,
            scale_multiplier_curve=scale_curve
        )
    
    def analyze_physics(self, frames: List[Tuple[int, np.ndarray]], video_meta) -> PhysicsAndTrajectories:
        """
        完整物理分析流程
        :param frames: 帧列表
        :param video_meta: 视频元数据
        :return: 物理轨迹数据
        """
        log_info("开始物理轨迹分析")
        
        # 1. 计算光流
        log_info("计算光流...")
        flow_data = self.calculate_optical_flow(frames)
        
        # 2. 分析镜头运动
        log_info("分析镜头运动...")
        camera_movements = self.analyze_camera_movement(flow_data, video_meta.fps)
        
        # 3. 检测交互元素
        log_info("检测交互元素...")
        interactive_elements = self.detect_interactive_elements(frames)
        
        # 4. 提取物体轨迹
        log_info("提取物体轨迹...")
        object_trajectories = self.extract_object_trajectories(frames)
        
        # 合并结果
        all_elements = interactive_elements + object_trajectories
        
        log_info(f"物理轨迹分析完成：{len(camera_movements)}个镜头运动，{len(all_elements)}个交互元素")
        
        return PhysicsAndTrajectories(
            camera_movement=camera_movements,
            interactive_elements=all_elements
        )

# 全局实例
trajectory_analyzer = TrajectoryAnalyzer()