from typing import Optional, Dict, List, Any, Union, Protocol
from enum import Enum
import json
import requests
import base64
import time

from pydantic import BaseModel
from app.core.config import settings


def log_info(message: str):
    """简单日志函数"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: {message}")


class ModelType(str, Enum):
    """支持的模型类型枚举"""
    VOLC_VLM = "volc_vlm"           # 火山引擎多模态
    VOLC_IMAGE = "volc_image"       # 火山图像生成
    VOLC_VIDEO = "volc_video"       # 火山视频生成
    QWEN_VL = "qwen_vl"             # 通义千问多模态
    GPT_4V = "gpt_4v"               # GPT-4V
    CLAUDE_3 = "claude_3"           # Claude 3
    STABLE_DIFFUSION = "stable_diffusion"  # Stable Diffusion
    RUNWAY_GEN3 = "runway_gen3"     # Runway Gen-3


class ModelConfig(BaseModel):
    """模型配置类"""
    model_type: ModelType
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    endpoint: Optional[str] = None
    model_name: Optional[str] = None
    priority: int = 10  # 优先级，数字越小优先级越高
    enabled: bool = True


class MultiModalService(Protocol):
    """多模态服务协议接口"""
    
    def analyze_image(self, image: str, prompt: str = "") -> Optional[Dict]:
        """分析图片内容"""
        ...
    
    def generate_image(self, prompt: str, **kwargs) -> Optional[List[str]]:
        """生成图片"""
        ...
    
    def generate_video(self, image: str, prompt: str = "", **kwargs) -> Optional[str]:
        """生成视频"""
        ...
    
    def inpaint_image(self, image: str, mask: str, prompt: str) -> Optional[List[str]]:
        """局部重绘"""
        ...


class VolcMultiModalService:
    """火山引擎多模态服务实现"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.access_key = config.api_key or settings.VOLC_ACCESS_KEY
        self.secret_key = config.api_secret or settings.VOLC_SECRET_KEY
        self.region = settings.VOLC_REGION
        
        # 尝试导入火山SDK
        self.visual_service = None
        try:
            from volcengine.visual.VisualService import VisualService
            if self.access_key and self.secret_key:
                self.visual_service = VisualService()
                self.visual_service.set_ak(self.access_key)
                self.visual_service.set_sk(self.secret_key)
                self.visual_service.set_region(self.region)
                log_info("火山引擎客户端初始化成功")
        except ImportError:
            log_info("火山引擎SDK未安装，将使用HTTP API模式")
        
        # 端点配置
        self.vlm_endpoint = config.endpoint or settings.VLM_MODEL_ENDPOINT
        self.image_gen_endpoint = settings.IMAGE_GEN_ENDPOINT
        self.video_gen_endpoint = settings.VIDEO_GEN_ENDPOINT
    
    def _image_to_base64(self, image: str) -> str:
        """将图像转换为base64"""
        if image.startswith("data:image"):
            return image.split(",")[1]
        elif len(image) > 1000:  # 已经是base64
            return image
        else:  # 本地路径
            with open(image, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    
    def analyze_image(self, image: str, prompt: str = "描述这张图片的内容，详细识别所有元素、文字、场景") -> Optional[Dict]:
        """分析图片内容"""
        image_base64 = self._image_to_base64(image)
        
        if not self.visual_service:
            log_info("火山服务未配置，返回模拟分析结果")
            return {
                "result": "success",
                "content": "这是一张游戏买量视频截图，包含游戏画面、UI界面元素、数值显示等",
                "marketing_type": "Gameplay_Loop",
                "confidence": 0.85
            }
        
        try:
            body = {
                "model": settings.VLM_MODEL_VERSION,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}}
                    ]
                }],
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
                return response.json()
            else:
                log_info(f"VLM请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            log_info(f"VLM分析异常: {str(e)}")
            return None
    
    def generate_image(self, prompt: str, negative_prompt: str = "", control_image: Optional[str] = None,
                      controlnet_type: str = "canny", control_weight: float = 0.75) -> Optional[List[str]]:
        """生成图片"""
        if not self.visual_service:
            log_info("火山服务未配置，返回模拟结果")
            return ["https://example.com/generated.png"]
        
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
            
            if control_image:
                control_base64 = self._image_to_base64(control_image)
                req["controlnet"] = {
                    "type": controlnet_type,
                    "weight": control_weight,
                    "image": control_base64
                }
            
            response = self.visual_service.images_generations(req)
            if response.get("code") == 0:
                return [item["url"] for item in response["data"]["images"]]
            else:
                log_info(f"图片生成失败: {response.get('message')}")
                return None
                
        except Exception as e:
            log_info(f"图片生成异常: {str(e)}")
            return None
    
    def generate_video(self, image: str, prompt: str = "", duration: int = 3, motion_bucket_id: int = 127) -> Optional[str]:
        """生成视频"""
        if not self.visual_service:
            log_info("火山服务未配置，返回模拟结果")
            return "https://example.com/generated.mp4"
        
        try:
            image_base64 = self._image_to_base64(image)
            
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
                return response["data"]["video_url"]
            else:
                log_info(f"视频生成失败: {response.get('message')}")
                return None
                
        except Exception as e:
            log_info(f"视频生成异常: {str(e)}")
            return None
    
    def inpaint_image(self, image: str, mask: str, prompt: str) -> Optional[List[str]]:
        """局部重绘"""
        if not self.visual_service:
            log_info("火山服务未配置，返回模拟结果")
            return ["https://example.com/inpainted.png"]
        
        try:
            image_base64 = self._image_to_base64(image)
            mask_base64 = self._image_to_base64(mask)
            
            req = {
                "model": "flux-fill-v1",
                "image": image_base64,
                "mask": mask_base64,
                "prompt": prompt,
                "width": 1024,
                "height": 1024,
                "num": 1,
                "steps": 30
            }
            
            response = self.visual_service.images_edits_inpainting(req)
            if response.get("code") == 0:
                return [item["url"] for item in response["data"]["images"]]
            else:
                log_info(f"局部重绘失败: {response.get('message')}")
                return None
                
        except Exception as e:
            log_info(f"局部重绘异常: {str(e)}")
            return None


class QwenVLService:
    """通义千问多模态服务实现"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.api_key = config.api_key
        self.endpoint = config.endpoint or "https://dashscope.aliyuncs.com/api/text/chat"
    
    def _image_to_base64(self, image: str) -> str:
        if image.startswith("data:image"):
            return image.split(",")[1]
        elif len(image) > 1000:
            return image
        else:
            with open(image, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    
    def analyze_image(self, image: str, prompt: str = "") -> Optional[Dict]:
        if not self.api_key:
            log_info("Qwen API Key未配置")
            return None
        
        try:
            image_base64 = self._image_to_base64(image)
            
            body = {
                "model": "qwen-vl-plus",
                "input": {
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"text": prompt or "描述这张图片"},
                            {"image": image_base64}
                        ]
                    }]
                },
                "parameters": {"max_tokens": 2000}
            }
            
            response = requests.post(
                self.endpoint,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                },
                json=body,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                log_info(f"Qwen请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            log_info(f"Qwen分析异常: {str(e)}")
            return None
    
    def generate_image(self, prompt: str, **kwargs) -> Optional[List[str]]:
        log_info("Qwen VL不支持图像生成，使用模拟结果")
        return ["https://example.com/qwen_generated.png"]
    
    def generate_video(self, image: str, prompt: str = "", **kwargs) -> Optional[str]:
        log_info("Qwen VL不支持视频生成，使用模拟结果")
        return "https://example.com/qwen_generated.mp4"
    
    def inpaint_image(self, image: str, mask: str, prompt: str) -> Optional[List[str]]:
        log_info("Qwen VL不支持局部重绘，使用模拟结果")
        return ["https://example.com/qwen_inpainted.png"]


class GPT4VService:
    """GPT-4V多模态服务实现"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.api_key = config.api_key
        self.endpoint = config.endpoint or "https://api.openai.com/v1/chat/completions"
    
    def _image_to_base64(self, image: str) -> str:
        if image.startswith("data:image"):
            return image.split(",")[1]
        elif len(image) > 1000:
            return image
        else:
            with open(image, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    
    def analyze_image(self, image: str, prompt: str = "") -> Optional[Dict]:
        if not self.api_key:
            log_info("GPT-4V API Key未配置")
            return None
        
        try:
            image_base64 = self._image_to_base64(image)
            
            body = {
                "model": "gpt-4o",
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt or "描述这张图片"},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}}
                    ]
                }],
                "max_tokens": 2000
            }
            
            response = requests.post(
                self.endpoint,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                },
                json=body,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                log_info(f"GPT-4V请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            log_info(f"GPT-4V分析异常: {str(e)}")
            return None
    
    def generate_image(self, prompt: str, **kwargs) -> Optional[List[str]]:
        if not self.api_key:
            log_info("GPT-4V API Key未配置")
            return None
        
        try:
            body = {
                "model": "dall-e-3",
                "prompt": prompt,
                "n": 1,
                "size": "1024x1024"
            }
            
            response = requests.post(
                "https://api.openai.com/v1/images/generations",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                },
                json=body,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return [item["url"] for item in result.get("data", [])]
            else:
                log_info(f"DALL-E请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            log_info(f"DALL-E生成异常: {str(e)}")
            return None
    
    def generate_video(self, image: str, prompt: str = "", **kwargs) -> Optional[str]:
        log_info("GPT-4V不支持视频生成，使用模拟结果")
        return "https://example.com/gpt4v_video.mp4"
    
    def inpaint_image(self, image: str, mask: str, prompt: str) -> Optional[List[str]]:
        log_info("GPT-4V不支持局部重绘，使用模拟结果")
        return ["https://example.com/gpt4v_inpainted.png"]


class ModelManager:
    """模型服务管理器 - 统一管理多种AI模型"""
    
    def __init__(self):
        self.services: Dict[ModelType, MultiModalService] = {}
        self.default_service: Optional[MultiModalService] = None
        self._load_configurations()
    
    def _load_configurations(self):
        """加载模型配置"""
        # 1. 加载火山引擎配置（默认首选）
        volc_config = ModelConfig(
            model_type=ModelType.VOLC_VLM,
            api_key=settings.VOLC_ACCESS_KEY,
            api_secret=settings.VOLC_SECRET_KEY,
            endpoint=settings.VLM_MODEL_ENDPOINT,
            priority=1,
            enabled=True
        )
        self.register_service(ModelType.VOLC_VLM, VolcMultiModalService(volc_config))
        
        # 2. 加载Qwen配置
        qwen_config = ModelConfig(
            model_type=ModelType.QWEN_VL,
            api_key=settings.QWEN_API_KEY,
            endpoint=settings.QWEN_ENDPOINT,
            priority=2,
            enabled=bool(settings.QWEN_API_KEY)
        )
        self.register_service(ModelType.QWEN_VL, QwenVLService(qwen_config))
        
        # 3. 加载GPT-4V配置
        gpt_config = ModelConfig(
            model_type=ModelType.GPT_4V,
            api_key=settings.OPENAI_API_KEY,
            priority=3,
            enabled=bool(settings.OPENAI_API_KEY)
        )
        self.register_service(ModelType.GPT_4V, GPT4VService(gpt_config))
        
        # 设置默认服务（优先级最高的可用服务）
        self._set_default_service()
    
    def register_service(self, model_type: ModelType, service: MultiModalService):
        """注册模型服务"""
        self.services[model_type] = service
        log_info(f"已注册模型服务: {model_type.value}")
    
    def _set_default_service(self):
        """设置默认服务（优先级最高的可用服务）"""
        enabled_services = [
            (type_, service) for type_, service in self.services.items()
            if isinstance(service, VolcMultiModalService) or hasattr(service.config, 'enabled') and service.config.enabled
        ]
        
        if enabled_services:
            # 按优先级排序
            enabled_services.sort(key=lambda x: x[1].config.priority if hasattr(x[1], 'config') else 10)
            self.default_service = enabled_services[0][1]
            log_info(f"默认模型服务已设置为: {enabled_services[0][0].value}")
        else:
            log_info("未找到可用的模型服务")
    
    def get_service(self, model_type: Optional[ModelType] = None) -> Optional[MultiModalService]:
        """获取指定类型的模型服务，未指定则返回默认服务"""
        if model_type:
            return self.services.get(model_type)
        
        return self.default_service
    
    def analyze_image(self, image: str, prompt: str = "", 
                     model_type: Optional[ModelType] = None) -> Optional[Dict]:
        """分析图片内容"""
        service = self.get_service(model_type)
        if not service:
            log_info("未找到可用的模型服务")
            return None
        
        return service.analyze_image(image, prompt)
    
    def generate_image(self, prompt: str, model_type: Optional[ModelType] = None, **kwargs) -> Optional[List[str]]:
        """生成图片"""
        service = self.get_service(model_type)
        if not service:
            log_info("未找到可用的模型服务")
            return None
        
        return service.generate_image(prompt, **kwargs)
    
    def generate_video(self, image: str, prompt: str = "", 
                      model_type: Optional[ModelType] = None, **kwargs) -> Optional[str]:
        """生成视频"""
        service = self.get_service(model_type)
        if not service:
            log_info("未找到可用的模型服务")
            return None
        
        return service.generate_video(image, prompt, **kwargs)
    
    def inpaint_image(self, image: str, mask: str, prompt: str, 
                     model_type: Optional[ModelType] = None) -> Optional[List[str]]:
        """局部重绘"""
        service = self.get_service(model_type)
        if not service:
            log_info("未找到可用的模型服务")
            return None
        
        return service.inpaint_image(image, mask, prompt)
    
    def list_services(self) -> List[Dict]:
        """列出所有已注册的服务"""
        result = []
        for type_, service in self.services.items():
            result.append({
                "model_type": type_.value,
                "enabled": service.config.enabled if hasattr(service, 'config') else True,
                "priority": service.config.priority if hasattr(service, 'config') else 10,
                "default": service == self.default_service
            })
        return result


# 全局单例
model_manager = ModelManager()

# 为了兼容旧代码，保留volc_client引用
from app.utils.volc_client import VolcClient
volc_client = VolcClient()