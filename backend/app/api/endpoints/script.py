from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.llm_service import llm_service

router = APIRouter()

class ScriptRequest(BaseModel):
    novel_text: str

@router.post("/generate")
async def generate_script(request: ScriptRequest):
    try:
        script = llm_service.generate_script(request.novel_text)
        return script
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
