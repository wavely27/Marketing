from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.image_service import image_service
import uuid

router = APIRouter()

class ImageRequest(BaseModel):
    prompt: str

@router.post("/generate")
async def generate_image(request: ImageRequest):
    try:
        filename = f"{uuid.uuid4()}.png"
        path = image_service.generate_image(request.prompt, filename)
        return {"path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
