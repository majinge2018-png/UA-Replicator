import json
import os
from typing import List, Dict, Any, Optional
import time
from datetime import datetime

from app.models.schema import VideoAnalysisResult
from app.core.config import settings


def log_info(message: str):
    """简单日志函数"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: {message}")


class AnalysisOutputService:
    """分析结果输出服务 - 负责JSON格式输出和持久化"""
    
    def __init__(self):
        self.output_dir = settings.OUTPUT_DIR
        os.makedirs(self.output_dir, exist_ok=True)
    
    def to_json(self, result: VideoAnalysisResult) -> str:
        """将分析结果转换为JSON字符串"""
        return result.model_dump_json(indent=2, ensure_ascii=False)
    
    def to_dict(self, result: VideoAnalysisResult) -> Dict[str, Any]:
        """将分析结果转换为字典"""
        return result.model_dump()
    
    def save_to_file(self, result: VideoAnalysisResult, task_id: str, 
                    filename: Optional[str] = None) -> str:
        """
        保存分析结果到文件
        :param result: 分析结果
        :param task_id: 任务ID
        :param filename: 自定义文件名
        :return: 文件路径
        """
        if filename is None:
            filename = f"analysis_result_{task_id}.json"
        
        # 创建任务目录
        task_dir = os.path.join(self.output_dir, task_id)
        os.makedirs(task_dir, exist_ok=True)
        
        # 保存主JSON文件
        file_path = os.path.join(task_dir, filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(self.to_json(result))
        
        log_info(f"分析结果已保存: {file_path}")
        return file_path
    
    def save_detailed_report(self, result: VideoAnalysisResult, task_id: str) -> str:
        """
        保存详细分析报告（包含统计信息和可视化数据）
        :return: 报告文件路径
        """
        task_dir = os.path.join(self.output_dir, task_id)
        os.makedirs(task_dir, exist_ok=True)
        
        # 构建详细报告
        report = self._build_detailed_report(result)
        
        report_path = os.path.join(task_dir, f"detailed_report_{task_id}.json")
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        log_info(f"详细报告已保存: {report_path}")
        return report_path
    
    def _build_detailed_report(self, result: VideoAnalysisResult) -> Dict[str, Any]:
        """构建详细报告"""
        report = {
            "report_version": "1.0",
            "generated_at": datetime.now().isoformat(),
            "analysis_summary": self._build_summary(result),
            "video_meta": self.to_dict(result)["video_meta"],
            "marketing_structure": self._build_marketing_summary(result),
            "physics_summary": self._build_physics_summary(result),
            "ui_summary": self._build_ui_summary(result),
            "key_timestamps": self._extract_key_timestamps(result),
            "actionable_insights": self._generate_insights(result)
        }
        return report
    
    def _build_summary(self, result: VideoAnalysisResult) -> Dict[str, Any]:
        """构建分析摘要"""
        marketing = result.marketing_structure
        total_duration = result.video_meta.duration_sec
        
        hook_duration = (marketing.hook_segment.frame_range[1] - 
                        marketing.hook_segment.frame_range[0]) / result.video_meta.fps
        gameplay_duration = (marketing.gameplay_segment.frame_range[1] - 
                           marketing.gameplay_segment.frame_range[0]) / result.video_meta.fps
        cta_duration = (marketing.cta_segment.frame_range[1] - 
                       marketing.cta_segment.frame_range[0]) / result.video_meta.fps
        
        return {
            "total_frames": result.video_meta.total_frames,
            "duration_seconds": total_duration,
            "analysis_time_ms": round(result.analysis_time_cost * 1000, 2),
            "hook_duration_pct": round(hook_duration / total_duration * 100, 2),
            "gameplay_duration_pct": round(gameplay_duration / total_duration * 100, 2),
            "cta_duration_pct": round(cta_duration / total_duration * 100, 2),
            "total_interactive_elements": len(result.physics_and_trajectories.interactive_elements),
            "total_ocr_milestones": len(result.ui_and_value_changes.ocr_milestones)
        }
    
    def _build_marketing_summary(self, result: VideoAnalysisResult) -> Dict[str, Any]:
        """构建营销结构摘要"""
        marketing = result.marketing_structure
        
        return {
            "hook": {
                "frame_range": list(marketing.hook_segment.frame_range),
                "time_range": [
                    marketing.hook_segment.frame_range[0] / result.video_meta.fps,
                    marketing.hook_segment.frame_range[1] / result.video_meta.fps
                ],
                "semantic_type": marketing.hook_segment.semantic_type,
                "confidence": marketing.hook_segment.confidence
            },
            "gameplay": {
                "frame_range": list(marketing.gameplay_segment.frame_range),
                "time_range": [
                    marketing.gameplay_segment.frame_range[0] / result.video_meta.fps,
                    marketing.gameplay_segment.frame_range[1] / result.video_meta.fps
                ],
                "semantic_type": marketing.gameplay_segment.semantic_type,
                "confidence": marketing.gameplay_segment.confidence
            },
            "cta": {
                "frame_range": list(marketing.cta_segment.frame_range),
                "time_range": [
                    marketing.cta_segment.frame_range[0] / result.video_meta.fps,
                    marketing.cta_segment.frame_range[1] / result.video_meta.fps
                ],
                "semantic_type": marketing.cta_segment.semantic_type,
                "confidence": marketing.cta_segment.confidence
            }
        }
    
    def _build_physics_summary(self, result: VideoAnalysisResult) -> Dict[str, Any]:
        """构建物理轨迹摘要"""
        physics = result.physics_and_trajectories
        
        camera_movements = []
        for cm in physics.camera_movement:
            camera_movements.append({
                "type": cm.type,
                "frame_range": list(cm.frame_range),
                "speed_px_per_frame": cm.speed_px_per_frame
            })
        
        interactive_elements = []
        for elem in physics.interactive_elements:
            elem_data = {
                "id": elem.id,
                "spawn_frame": elem.spawn_frame,
                "despawn_frame": elem.despawn_frame,
                "path_length": len(elem.path) if elem.path else 0
            }
            if elem.scale_multiplier_curve:
                elem_data["scale_changes"] = elem.scale_multiplier_curve
            interactive_elements.append(elem_data)
        
        return {
            "camera_movements": camera_movements,
            "interactive_elements": interactive_elements,
            "total_movement_segments": len(camera_movements),
            "total_interactive_objects": len(interactive_elements)
        }
    
    def _build_ui_summary(self, result: VideoAnalysisResult) -> Dict[str, Any]:
        """构建UI数值摘要"""
        ui = result.ui_and_value_changes
        
        milestones = []
        positive_count = 0
        negative_count = 0
        
        for milestone in ui.ocr_milestones:
            milestones.append({
                "frame": milestone.frame,
                "time_seconds": milestone.frame / result.video_meta.fps,
                "element": milestone.element,
                "raw_text": milestone.raw_text,
                "parsed_value": milestone.parsed_value,
                "color_type": milestone.color_type.value,
                "bbox": list(milestone.bbox)
            })
            
            if milestone.color_type.value == "Green_Positive":
                positive_count += 1
            elif milestone.color_type.value == "Red_Negative":
                negative_count += 1
        
        return {
            "ocr_milestones": milestones,
            "positive_milestones_count": positive_count,
            "negative_milestones_count": negative_count,
            "total_ui_elements": len(ui.ui_elements)
        }
    
    def _extract_key_timestamps(self, result: VideoAnalysisResult) -> List[Dict[str, Any]]:
        """提取关键时间戳"""
        timestamps = []
        
        # Hook开始
        timestamps.append({
            "type": "hook_start",
            "frame": result.marketing_structure.hook_segment.frame_range[0],
            "time_seconds": result.marketing_structure.hook_segment.frame_range[0] / result.video_meta.fps,
            "description": "钩子区域开始"
        })
        
        # Hook结束/Gameplay开始
        timestamps.append({
            "type": "gameplay_start",
            "frame": result.marketing_structure.gameplay_segment.frame_range[0],
            "time_seconds": result.marketing_structure.gameplay_segment.frame_range[0] / result.video_meta.fps,
            "description": "玩法区域开始"
        })
        
        # Gameplay结束/CTA开始
        timestamps.append({
            "type": "cta_start",
            "frame": result.marketing_structure.cta_segment.frame_range[0],
            "time_seconds": result.marketing_structure.cta_segment.frame_range[0] / result.video_meta.fps,
            "description": "落版区域开始"
        })
        
        # OCR里程碑
        for milestone in result.ui_and_value_changes.ocr_milestones:
            timestamps.append({
                "type": "value_change",
                "frame": milestone.frame,
                "time_seconds": milestone.frame / result.video_meta.fps,
                "description": f"数值变化: {milestone.element} = {milestone.raw_text}",
                "element": milestone.element,
                "value": milestone.raw_text,
                "color_type": milestone.color_type.value
            })
        
        # 交互元素出现
        for elem in result.physics_and_trajectories.interactive_elements:
            timestamps.append({
                "type": "element_spawn",
                "frame": elem.spawn_frame,
                "time_seconds": elem.spawn_frame / result.video_meta.fps,
                "description": f"交互元素出现: {elem.id}",
                "element_id": elem.id
            })
        
        # 按帧排序
        timestamps.sort(key=lambda x: x["frame"])
        
        return timestamps
    
    def _generate_insights(self, result: VideoAnalysisResult) -> List[Dict[str, Any]]:
        """生成可操作的洞察建议"""
        insights = []
        summary = self._build_summary(result)
        
        # 时长比例分析
        if summary["hook_duration_pct"] < 20:
            insights.append({
                "type": "warning",
                "title": "钩子时长较短",
                "description": f"钩子区域仅占{summary['hook_duration_pct']}%，建议延长钩子时长以提高点击率",
                "suggestion": "考虑增加更吸引人的开场效果"
            })
        
        if summary["cta_duration_pct"] < 10:
            insights.append({
                "type": "info",
                "title": "CTA区域紧凑",
                "description": f"落版区域占{summary['cta_duration_pct']}%，确保CTA信息清晰可见",
                "suggestion": "检查CTA按钮是否足够醒目"
            })
        
        # 交互元素分析
        if summary["total_interactive_elements"] == 0:
            insights.append({
                "type": "warning",
                "title": "未检测到交互元素",
                "description": "视频中未检测到手势指引等交互元素",
                "suggestion": "考虑添加手势指引提升用户参与感"
            })
        
        # OCR里程碑分析
        if summary["negative_milestones_count"] > summary["positive_milestones_count"]:
            insights.append({
                "type": "info",
                "title": "负面反馈较多",
                "description": f"检测到{summary['negative_milestones_count']}个负面反馈点，多于正面反馈",
                "suggestion": "优化游戏难度曲线，减少失败次数"
            })
        
        # 分析耗时分析
        if summary["analysis_time_ms"] > 30000:
            insights.append({
                "type": "info",
                "title": "分析耗时较长",
                "description": f"分析耗时{summary['analysis_time_ms']/1000:.1f}秒，建议优化",
                "suggestion": "考虑减少抽帧数量或使用更轻量级的分析模型"
            })
        
        return insights
    
    def load_from_file(self, task_id: str, filename: Optional[str] = None) -> Optional[Dict]:
        """
        从文件加载分析结果
        :param task_id: 任务ID
        :param filename: 文件名
        :return: 分析结果字典
        """
        task_dir = os.path.join(self.output_dir, task_id)
        
        if filename is None:
            # 查找最新的分析结果文件
            files = [f for f in os.listdir(task_dir) if f.startswith("analysis_result_")]
            if not files:
                return None
            filename = sorted(files)[-1]
        
        file_path = os.path.join(task_dir, filename)
        
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        
        return None
    
    def export_for_redraw(self, result: VideoAnalysisResult, task_id: str) -> str:
        """
        导出用于重绘的精简数据格式
        :return: 导出文件路径
        """
        task_dir = os.path.join(self.output_dir, task_id)
        os.makedirs(task_dir, exist_ok=True)
        
        # 提取重绘所需的关键信息
        redraw_data = {
            "video_meta": {
                "width": result.video_meta.width,
                "height": result.video_meta.height,
                "fps": result.video_meta.fps,
                "total_frames": result.video_meta.total_frames
            },
            "marketing_structure": {
                "hook": {
                    "start_frame": result.marketing_structure.hook_segment.frame_range[0],
                    "end_frame": result.marketing_structure.hook_segment.frame_range[1]
                },
                "gameplay": {
                    "start_frame": result.marketing_structure.gameplay_segment.frame_range[0],
                    "end_frame": result.marketing_structure.gameplay_segment.frame_range[1]
                },
                "cta": {
                    "start_frame": result.marketing_structure.cta_segment.frame_range[0],
                    "end_frame": result.marketing_structure.cta_segment.frame_range[1]
                }
            },
            "trajectories": [],
            "ui_elements": []
        }
        
        # 添加轨迹数据
        for elem in result.physics_and_trajectories.interactive_elements:
            redraw_data["trajectories"].append({
                "id": elem.id,
                "spawn_frame": elem.spawn_frame,
                "despawn_frame": elem.despawn_frame or result.video_meta.total_frames,
                "path": elem.path,
                "scale_curve": elem.scale_multiplier_curve
            })
        
        # 添加UI元素数据
        for milestone in result.ui_and_value_changes.ocr_milestones:
            redraw_data["ui_elements"].append({
                "frame": milestone.frame,
                "element": milestone.element,
                "text": milestone.raw_text,
                "bbox": list(milestone.bbox),
                "color_type": milestone.color_type.value
            })
        
        export_path = os.path.join(task_dir, f"redraw_data_{task_id}.json")
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(redraw_data, f, indent=2, ensure_ascii=False)
        
        log_info(f"重绘数据已导出: {export_path}")
        return export_path


# 全局实例
analysis_output_service = AnalysisOutputService()