import cv2
import numpy as np
from typing import List, Tuple, Dict, Optional
import time
import os

from app.core.config import settings

def log_info(message: str):
    """简单日志函数"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: {message}")

class SpriteSkinningService:
    """Sprite Skinning服务 - 实现2D骨骼重绘，低成本动态角色动画"""
    
    def __init__(self):
        self.output_dir = os.path.join(settings.OUTPUT_DIR, "skinning")
        os.makedirs(self.output_dir, exist_ok=True)
    
    def create_bone_structure(self, num_bones: int = 5) -> List[Dict]:
        """
        创建默认骨骼结构
        :param num_bones: 骨骼数量
        :return: 骨骼结构列表
        """
        bones = []
        for i in range(num_bones):
            bone = {
                "id": f"bone_{i}",
                "name": f"Bone {i}",
                "parent": i - 1 if i > 0 else None,
                "local_position": np.array([0.0, 0.0]),
                "local_rotation": 0.0,  # 弧度
                "local_scale": np.array([1.0, 1.0]),
                "position": np.array([0.0, 0.0]),
                "rotation": 0.0,
                "scale": np.array([1.0, 1.0]),
                "weight_matrix": None
            }
            bones.append(bone)
        
        return bones
    
    def calculate_bone_weights(self, image_size: Tuple[int, int], 
                               bones: List[Dict]) -> np.ndarray:
        """
        计算每个像素的骨骼权重矩阵
        :param image_size: 图像尺寸 (h, w)
        :param bones: 骨骼列表
        :return: 权重矩阵 (h, w, num_bones)
        """
        h, w = image_size
        num_bones = len(bones)
        
        weights = np.zeros((h, w, num_bones), dtype=np.float32)
        
        # 为每个骨骼创建影响区域
        for i, bone in enumerate(bones):
            bone_pos = bone["position"]
            bone_id = int(bone["id"].split("_")[1])
            
            # 创建径向权重衰减
            y, x = np.indices((h, w))
            dist = np.sqrt((x - bone_pos[0] - w//2)**2 + (y - bone_pos[1] - h//2)**2)
            
            # 使用高斯函数计算权重
            sigma = min(h, w) / (2 * num_bones)
            weight = np.exp(-dist**2 / (2 * sigma**2))
            
            weights[:, :, i] = weight
        
        # 归一化权重（每行和为1）
        total = np.sum(weights, axis=2, keepdims=True)
        total[total < 1e-6] = 1.0  # 避免除以零
        weights = weights / total
        
        return weights
    
    def apply_bone_transform(self, image: np.ndarray, 
                           bones: List[Dict],
                           bone_weights: np.ndarray,
                           target_bones: Optional[List[Dict]] = None) -> np.ndarray:
        """
        应用骨骼变换（Skinning）
        :param image: 输入图像
        :param bones: 当前骨骼状态
        :param bone_weights: 骨骼权重矩阵
        :param target_bones: 目标骨骼状态（可选）
        :return: 变换后的图像
        """
        if target_bones is None:
            return image.copy()
        
        h, w = image.shape[:2]
        num_bones = len(bones)
        
        # 创建结果图像
        result = np.zeros_like(image)
        
        # 创建坐标网格
        y_coords, x_coords = np.indices((h, w))
        coords = np.stack([x_coords, y_coords], axis=-1).reshape(-1, 2)
        
        transformed_coords = np.zeros_like(coords, dtype=np.float32)
        
        # 对每个骨骼应用变换
        for i in range(num_bones):
            # 获取当前和目标变换
            curr_bone = bones[i]
            targ_bone = target_bones[i]
            
            # 计算旋转矩阵
            curr_angle = curr_bone["rotation"]
            targ_angle = targ_bone["rotation"]
            delta_angle = targ_angle - curr_angle
            
            cos_ang = np.cos(delta_angle)
            sin_ang = np.sin(delta_angle)
            rotation_mat = np.array([[cos_ang, -sin_ang], [sin_ang, cos_ang]])
            
            # 计算平移
            delta_pos = targ_bone["position"] - curr_bone["position"]
            
            # 计算缩放
            scale_factor = targ_bone["scale"] / curr_bone["scale"]
            
            # 围绕骨骼中心应用变换
            bone_center = curr_bone["position"] + np.array([w//2, h//2])
            
            # 获取权重
            weights = bone_weights[:, :, i].reshape(-1, 1)
            
            # 对每个像素应用变换
            centered = coords - bone_center
            scaled = centered * scale_factor
            rotated = np.dot(scaled, rotation_mat.T)
            translated = rotated + bone_center + delta_pos
            
            # 按权重混合
            transformed_coords += translated * weights
        
        # 插值采样
        transformed_coords = transformed_coords.reshape(h, w, 2)
        
        # 使用双线性插值
        result = self.bilinear_interpolate(image, transformed_coords[:, :, 0], transformed_coords[:, :, 1])
        
        return result
    
    def bilinear_interpolate(self, image: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """双线性插值"""
        h, w = image.shape[:2]
        
        # 边界检查
        x = np.clip(x, 0, w - 1)
        y = np.clip(y, 0, h - 1)
        
        x0 = np.floor(x).astype(int)
        y0 = np.floor(y).astype(int)
        x1 = np.minimum(x0 + 1, w - 1)
        y1 = np.minimum(y0 + 1, h - 1)
        
        # 计算权重
        dx = x - x0
        dy = y - y0
        
        # 插值
        result = np.zeros_like(image)
        for c in range(image.shape[2]) if len(image.shape) == 3 else [0]:
            img_c = image if len(image.shape) == 2 else image[:, :, c]
            
            v00 = img_c[y0, x0]
            v01 = img_c[y0, x1]
            v10 = img_c[y1, x0]
            v11 = img_c[y1, x1]
            
            v0 = v00 * (1 - dx) + v01 * dx
            v1 = v10 * (1 - dx) + v11 * dx
            v = v0 * (1 - dy) + v1 * dy
            
            if len(image.shape) == 3:
                result[:, :, c] = v
            else:
                result = v
        
        return result
    
    def create_animation_sequence(self, base_image: np.ndarray, 
                                  trajectory: List[Tuple[float, float]],
                                  num_frames: int = 30) -> List[np.ndarray]:
        """
        基于轨迹创建动画序列
        :param base_image: 基础图像（静态角色）
        :param trajectory: 运动轨迹点
        :param num_frames: 生成帧数量
        :return: 动画帧序列
        """
        log_info(f"创建动画序列，帧数: {num_frames}")
        
        h, w = base_image.shape[:2]
        
        # 创建骨骼结构
        bones = self.create_bone_structure(3)  # 3个骨骼：身体+2个肢体
        bones[0]["position"] = np.array([0.0, 0.0])
        bones[1]["position"] = np.array([-20.0, 10.0])
        bones[2]["position"] = np.array([20.0, 10.0])
        
        # 计算骨骼权重
        bone_weights = self.calculate_bone_weights((h, w), bones)
        
        # 创建动画帧
        animation_frames = []
        
        for frame_idx in range(num_frames):
            # 计算当前在轨迹中的位置
            trajectory_idx = min(frame_idx * len(trajectory) // num_frames, len(trajectory) - 1)
            target_pos = np.array(trajectory[trajectory_idx])
            
            # 创建目标骨骼状态
            target_bones = []
            for bone in bones:
                target_bone = bone.copy()
                target_bone["position"] = target_pos
                
                # 添加一些自然摆动
                time_factor = 2 * np.pi * frame_idx / num_frames
                target_bone["rotation"] = np.sin(time_factor) * 0.2
                
                target_bones.append(target_bone)
            
            # 应用骨骼变换
            transformed = self.apply_bone_transform(base_image, bones, bone_weights, target_bones)
            animation_frames.append(transformed)
        
        log_info("动画序列创建完成")
        return animation_frames
    
    def optimize_animation_with_keyframes(self, keyframes: List[np.ndarray],
                                         trajectory: List[Tuple[float, float]],
                                         num_output_frames: int) -> List[np.ndarray]:
        """
        使用关键帧优化动画（减少AI调用次数）
        :param keyframes: 关键帧（AI生成的少数几帧）
        :param trajectory: 运动轨迹
        :param num_output_frames: 输出帧数
        :return: 完整动画序列
        """
        log_info("使用关键帧优化动画")
        
        # 对每个关键帧应用Sprite Skinning
        optimized_frames = []
        keyframe_count = len(keyframes)
        
        for output_frame_idx in range(num_output_frames):
            # 找到最近的关键帧
            keyframe_idx = output_frame_idx * keyframe_count // num_output_frames
            keyframe_idx = min(keyframe_idx, keyframe_count - 1)
            
            base_keyframe = keyframes[keyframe_idx]
            
            # 在关键帧之间插值
            if keyframe_idx < keyframe_count - 1:
                # 计算插值权重
                local_t = (output_frame_idx - keyframe_idx * num_output_frames // keyframe_count) / (num_output_frames // keyframe_count)
                local_t = np.clip(local_t, 0.0, 1.0)
                
                # 混合相邻关键帧
                next_keyframe = keyframes[keyframe_idx + 1]
                interpolated = (1 - local_t) * base_keyframe + local_t * next_keyframe
            else:
                interpolated = base_keyframe
            
            optimized_frames.append(interpolated.astype(np.uint8))
        
        log_info(f"动画优化完成，生成 {len(optimized_frames)} 帧")
        return optimized_frames
    
    def save_animation(self, frames: List[np.ndarray], output_path: str, 
                      fps: int = 30, video_format: str = "mp4") -> bool:
        """
        保存动画为视频
        :param frames: 帧序列
        :param output_path: 输出路径
        :param fps: 帧率
        :param video_format: 视频格式
        :return: 是否成功
        """
        try:
            if len(frames) < 2:
                log_info("帧数量不足，无法生成视频")
                return False
            
            h, w = frames[0].shape[:2]
            
            # 创建视频写入器
            if video_format == "mp4":
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            elif video_format == "avi":
                fourcc = cv2.VideoWriter_fourcc(*'XVID')
            else:
                log_info(f"不支持的视频格式: {video_format}")
                return False
            
            writer = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
            
            for frame in frames:
                # 确保帧格式正确
                if len(frame.shape) == 2:
                    frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                elif frame.shape[2] == 4:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                
                writer.write(frame)
            
            writer.release()
            log_info(f"动画已保存: {output_path}")
            return True
            
        except Exception as e:
            log_info(f"动画保存失败: {str(e)}")
            return False
    
    def generate_animated_assets(self, base_asset: np.ndarray, 
                                 trajectory: List[Tuple[float, float]],
                                 task_id: str,
                                 num_frames: int = 30) -> str:
        """
        生成完整的动画资产包
        :param base_asset: 基础静态资产
        :param trajectory: 运动轨迹
        :param task_id: 任务ID
        :param num_frames: 动画帧数
        :return: 输出目录路径
        """
        output_dir = os.path.join(self.output_dir, f"animation_{task_id}")
        os.makedirs(output_dir, exist_ok=True)
        
        log_info(f"生成动画资产包: {output_dir}")
        
        # 创建动画序列
        animation_frames = self.create_animation_sequence(base_asset, trajectory, num_frames)
        
        # 保存单独的帧
        for i, frame in enumerate(animation_frames):
            frame_path = os.path.join(output_dir, f"frame_{i:04d}.png")
            cv2.imwrite(frame_path, frame)
        
        # 保存完整视频
        video_path = os.path.join(output_dir, "animation.mp4")
        self.save_animation(animation_frames, video_path)
        
        # 保存元数据
        import json
        metadata = {
            "task_id": task_id,
            "num_frames": num_frames,
            "fps": 30,
            "duration": num_frames / 30,
            "trajectory_length": len(trajectory),
            "generated_at": time.time()
        }
        
        with open(os.path.join(output_dir, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)
        
        log_info("动画资产包生成完成")
        return output_dir

# 全局实例
sprite_skinning_service = SpriteSkinningService()