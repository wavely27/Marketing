from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.video_service import video_service
import uuid

router = APIRouter()

class SceneVideoRequest(BaseModel):
    image_path: str
    audio_path: str
    text: str
    duration: float

@router.post("/compose_scene")
async def compose_scene_video(request: SceneVideoRequest):
    try:
        filename = f"{uuid.uuid4()}.mp4"
        path = video_service.create_scene_video(
            request.image_path, 
            request.audio_path,
            request.text, 
            request.duration, 
            filename
        )
        return {"path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
