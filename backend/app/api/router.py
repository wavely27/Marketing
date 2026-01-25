from fastapi import APIRouter
from app.api.endpoints import script, image, audio, video, workflow, novel

api_router = APIRouter()

# 注册各模块路由
api_router.include_router(script.router, prefix="/script", tags=["Script"])
api_router.include_router(image.router, prefix="/image", tags=["Image"])
api_router.include_router(audio.router, prefix="/audio", tags=["Audio"])
api_router.include_router(video.router, prefix="/video", tags=["Video"])
api_router.include_router(workflow.router, prefix="/workflow", tags=["Workflow"])
api_router.include_router(novel.router, prefix="/novel", tags=["Novel"])
