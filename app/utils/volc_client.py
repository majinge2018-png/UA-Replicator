import json
import base64
import requests
from typing import Optional, Dict, List, Any
from loguru import logger

from app.core.config import settings

# 尝试导入火山引擎SDK，如果失败则使用模拟模式
try:
    from volcengine.visual.VisualService import VisualService
    VOLC_SDK_AVAILABLE = True
except ImportError:
    VisualService = None
    VOLC_SDK_AVAILABLE = False
    logger.info("火山引擎SDK未安装，将使用HTTP API模式")


class VolcClient:
    """火山引擎API客户端封装
    支持多模态理解、图像生成、视频生成等能力
    """
    
    def __init__(self):
        self.access_key = settings.VOLC_ACCESS_KEY
        self.secret_key = settings.VOLC_SECRET_KEY
        self.region = settings.VOLC_REGION
        
        # 初始化视觉服务
        self.visual_service = None
        if VOLC_SDK_AVAILABLE and self.access_key and self.secret_key:
            self.visual_service = VisualService()
            self.visual_service.set_ak(self.access_key)
            self.visual_service.set_sk(self.secret_key)
            self.visual_service.set_region(self.region)
        
        # 端点配置
        self.vlm_endpoint = settings.VLM_MODEL_ENDPOINT
        self.image_gen_endpoint = settings.IMAGE_GEN_ENDPOINT
        self.video_gen_endpoint = settings.VIDEO_GEN_ENDPOINT
        
        logger.info("火山引擎客户端初始化完成" if self.visual_service else "火山引擎客户端未配置AK/SK，将使用模拟模式")
    
    def image_to_base64(self, image_path: str) -> str:
        """将图像文件转换为base64编码"""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    
    def analyze_image(self, image: str, prompt: str = "描述这张图片的内容，详细识别所有元素、文字、场景") -> Optional[Dict]:
        """
        调用多模态大模型分析图片
        :param image: 图片本地路径或base64编码
        :param prompt: 分析提示词
        :return: 分析结果
        """
        if not self.visual_service:
            logger.warning("火山服务未配置，返回模拟结果")
            return {"result": "模拟分析结果", "content": "这是一张测试图片"}
        
        try:
            # 处理图片输入
            if image.startswith("data:image"):
                image_base64 = image.split(",")[1]
            elif len(image) > 1000:  # 已经是base64
                image_base64 = image
            else:  # 本地路径
                image_base64 = self.image_to_base64(image)
            
            # 构造请求
            body = {
                "model": settings.VLM_MODEL_VERSION,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}}
                        ]
                    }
                ],
                "max_tokens": 2000,
                "temperature": 0.1
            }
            
            response = requests.post(
                self.vlm_endpoint,
                headers={"Content-Type": "application/json"},
                auth=(self.access_key, self.secret_key),
                json=body,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result
            else:
                logger.error(f"VLM请求失败: {response.status_code}, {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"VLM分析异常: {str(e)}")
            return None
    
    def generate_image(self, prompt: str, negative_prompt: str = "", control_image: Optional[str] = None, 
                      controlnet_type: str = "canny", control_weight: float = 0.75) -> Optional[List[str]]:
        """
        调用Seedream生成图片
        :param prompt: 生成提示词
        :param negative_prompt: 反向提示词
        :param control_image: 控制图base64或路径（ControlNet用）
        :param controlnet_type: 控制网类型：canny/pose/depth等
        :param control_weight: 控制权重0-1
        :return: 生成的图片URL列表
        """
        if not self.visual_service:
            logger.warning("火山服务未配置，返回模拟结果")
            return ["https://example.com/generated_image.png"]
        
        try:
            req = {
                "model": settings.IMAGE_GEN_MODEL,
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "width": 1024,
                "height": 1024,
                "num": 1,
                "seed": -1,
                "steps": 30,
                "cfg_scale": 7.0
            }
            
            # 添加ControlNet参数
            if control_image:
                if control_image.startswith("data:image"):
                    control_base64 = control_image.split(",")[1]
                elif len(control_image) > 1000:
                    control_base64 = control_image
                else:
                    control_base64 = self.image_to_base64(control_image)
                
                req["controlnet"] = {
                    "type": controlnet_type,
                    "weight": control_weight,
                    "image": control_base64
                }
            
            response = self.visual_service.images_generations(req)
            if response.get("code") == 0:
                images = [item["url"] for item in response["data"]["images"]]
                logger.info(f"生成图片成功: {len(images)}张")
                return images
            else:
                logger.error(f"图片生成失败: {response.get('code')}, {response.get('message')}")
                return None
                
        except Exception as e:
            logger.error(f"图片生成异常: {str(e)}")
            return None
    
    def generate_video(self, image: str, prompt: str = "", duration: int = 3, motion_bucket_id: int = 127) -> Optional[str]:
        """
        调用Seedance生成视频
        :param image: 起始图片路径或base64
        :param prompt: 生成提示词
        :param duration: 视频时长秒
        :param motion_bucket_id: 运动幅度，越大运动越剧烈
        :return: 生成的视频URL
        """
        if not self.visual_service:
            logger.warning("火山服务未配置，返回模拟结果")
            return "https://example.com/generated_video.mp4"
        
        try:
            # 处理图片
            if image.startswith("data:image"):
                image_base64 = image.split(",")[1]
            elif len(image) > 1000:
                image_base64 = image
            else:
                image_base64 = self.image_to_base64(image)
            
            req = {
                "model": settings.VIDEO_GEN_MODEL,
                "image": image_base64,
                "prompt": prompt,
                "duration": duration,
                "motion_bucket_id": motion_bucket_id,
                "cfg_scale": 7.0
            }
            
            response = self.visual_service.videos_generations(req)
            if response.get("code") == 0:
                video_url = response["data"]["video_url"]
                logger.info(f"生成视频成功: {video_url}")
                return video_url
            else:
                logger.error(f"视频生成失败: {response.get('code')}, {response.get('message')}")
                return None
                
        except Exception as e:
            logger.error(f"视频生成异常: {str(e)}")
            return None
    
    def inpaint_image(self, image: str, mask: str, prompt: str) -> Optional[List[str]]:
        """
        局部重绘
        :param image: 原图路径或base64
        :param mask: mask图路径或base64，白色为重绘区域
        :param prompt: 重绘提示词
        :return: 重绘后的图片URL
        """
        if not self.visual_service:
            logger.warning("火山服务未配置，返回模拟结果")
            return ["https://example.com/inpainted_image.png"]
        
        try:
            # 转换为base64
            if not image.startswith("data:image") and len(image) < 1000:
                image = self.image_to_base64(image)
            if not mask.startswith("data:image") and len(mask) < 1000:
                mask = self.image_to_base64(mask)
            
            req = {
                "model": "flux-fill-v1",
                "image": image,
                "mask": mask,
                "prompt": prompt,
                "width": 1024,
                "height": 1024,
                "num": 1,
                "steps": 30
            }
            
            response = self.visual_service.images_edits_inpainting(req)
            if response.get("code") == 0:
                images = [item["url"] for item in response["data"]["images"]]
                logger.info(f"局部重绘成功: {len(images)}张")
                return images
            else:
                logger.error(f"局部重绘失败: {response.get('code')}, {response.get('message')}")
                return None
                
        except Exception as e:
            logger.error(f"局部重绘异常: {str(e)}")
            return None

# 全局单例
volc_client = VolcClient()