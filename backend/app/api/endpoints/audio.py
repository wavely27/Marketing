from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.audio_service import audio_service
import uuid

router = APIRouter()

class AudioRequest(BaseModel):
    text: str
    voice: str = "sambert-zhihao-v1"

@router.post("/generate")
async def generate_audio(request: AudioRequest):
    try:
        filename = f"{uuid.uuid4()}.mp3"
        path = audio_service.generate_audio(request.text, request.voice, filename)
        return {"path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
