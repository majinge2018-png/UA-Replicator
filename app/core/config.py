from pydantic_settings import BaseSettings
from typing import Optional
import os

VERSION = "0.1.0"

class Settings(BaseSettings):
    # 基础配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    VERSION: str = VERSION
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # 火山引擎配置（首选）
    VOLC_ACCESS_KEY: Optional[str] = None
    VOLC_SECRET_KEY: Optional[str] = None
    VOLC_REGION: str = "cn-beijing"
    
    # 模型端点配置
    VLM_MODEL_ENDPOINT: str = ""
    VLM_MODEL_VERSION: str = "v1"
    IMAGE_GEN_ENDPOINT: str = ""
    IMAGE_GEN_MODEL: str = "seedream-v3"
    VIDEO_GEN_ENDPOINT: str = ""
    VIDEO_GEN_MODEL: str = "seedance-v2"
    
    # 其他模型配置（可选）
    QWEN_API_KEY: Optional[str] = None
    QWEN_ENDPOINT: str = "https://dashscope.aliyuncs.com/api/text/chat"
    
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_ENDPOINT: str = "https://api.openai.com/v1/chat/completions"
    
    # 文件存储配置
    UPLOAD_DIR: str = "./uploads"
    OUTPUT_DIR: str = "./outputs"
    CACHE_DIR: str = "./cache"
    MAX_UPLOAD_SIZE: int = 536870912  # 512MB
    
    # OSS配置
    OSS_ACCESS_KEY: Optional[str] = None
    OSS_SECRET_KEY: Optional[str] = None
    OSS_ENDPOINT: Optional[str] = None
    OSS_BUCKET: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

# 确保目录存在
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.OUTPUT_DIR, exist_ok=True)
os.makedirs(settings.CACHE_DIR, exist_ok=True)
