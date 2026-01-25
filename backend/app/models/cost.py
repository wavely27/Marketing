from pydantic import BaseModel
from typing import Optional, List


class LLMUsage(BaseModel):
    model: str
    input_tokens: int
    output_tokens: int


class ImageUsage(BaseModel):
    model: str
    count: int


class AudioUsage(BaseModel):
    model: str
    characters: int


class APIUsage(BaseModel):
    llm: Optional[LLMUsage] = None
    images: Optional[List[ImageUsage]] = None
    audios: Optional[List[AudioUsage]] = None
