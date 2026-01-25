import os
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Video Generator"
    VERSION: str = "0.3.0"
    API_V1_STR: str = "/api/v1"
    
    # 阿里百炼
    DASHSCOPE_API_KEY: str = ""

    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    
    # CORS 配置（生产环境应设置具体域名列表）
    CORS_ORIGINS: str = "*"
    
    # 存储路径
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    OUTPUT_DIR: str = os.path.join(BASE_DIR, "output")
    TEMP_DIR: str = os.path.join(BASE_DIR, "temp")
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()

# 确保目录存在
os.makedirs(settings.OUTPUT_DIR, exist_ok=True)
os.makedirs(settings.TEMP_DIR, exist_ok=True)
