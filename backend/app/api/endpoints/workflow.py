from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.core.config import settings
from app.services.llm_service import llm_service
from app.services.image_service import image_service
from app.services.audio_service import audio_service
from app.services.video_service import video_service
import uuid
import os
import asyncio

router = APIRouter()

class WorkflowRequest(BaseModel):
    novel_text: str

class WorkflowResponse(BaseModel):
    task_id: str
    status: str

# 简单的内存任务存储 (实际生产应使用 Redis)
tasks = {}

async def process_workflow(task_id: str, novel_text: str):
    tasks[task_id] = {"status": "processing", "step": "script_generation"}
    try:
        # 1. 生成脚本
        print(f"[{task_id}] Generating script...")
        script = llm_service.generate_script(novel_text)
        tasks[task_id]["script"] = script
        tasks[task_id]["step"] = "asset_generation"
        
        scenes = script.get("scenes", [])
        scene_videos = []
        
        # 2. 并行生成素材 (Image & Audio)
        # 简单起见，这里先串行，后续优化为 asyncio.gather
        
        for i, scene in enumerate(scenes):
            scene_id = scene.get("scene_id", i)
            print(f"[{task_id}] Processing scene {scene_id}...")
            
            # 生成图片
            prompt = scene["image_prompt"]["positive"]
            img_filename = f"{task_id}_scene_{scene_id}.png"
            img_path = image_service.generate_image(prompt, img_filename)
            
            # 生成音频
            text = scene["narration"]["text"]
            # 简单映射情感 (实际应更复杂)
            voice = "sambert-zhihao-v1" # 默认男声
            audio_filename = f"{task_id}_scene_{scene_id}.mp3"
            audio_path = audio_service.generate_audio(text, voice, audio_filename)
            
            # 3. 合成场景视频
            duration = scene.get("duration", 3.0)
            video_filename = f"{task_id}_scene_{scene_id}.mp4"
            video_path = video_service.create_scene_video(img_path, audio_path, text, duration, video_filename)
            
            scene_videos.append(video_path)
        
        tasks[task_id]["step"] = "video_concatenation"
        
        # 4. 拼接最终视频
        print(f"[{task_id}] Concatenating videos...")
        final_filename = f"{task_id}_final.mp4"
        final_path = video_service.concat_videos(scene_videos, final_filename)
        
        # 转换为 URL
        # 返回相对路径，让前端决定 Base URL (或者通过代理访问)
        relative_path = os.path.relpath(final_path, settings.OUTPUT_DIR)
        video_url = f"/static/{relative_path}"
        
        tasks[task_id]["status"] = "completed"
        tasks[task_id]["result_video"] = video_url
        print(f"[{task_id}] Workflow completed: {video_url}")
        
    except Exception as e:
        print(f"[{task_id}] Workflow failed: {e}")
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["error"] = str(e)

@router.post("/start")
async def start_workflow(request: WorkflowRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    tasks[task_id] = {"status": "pending"}
    
    background_tasks.add_task(process_workflow, task_id, request.novel_text)
    
    return {"task_id": task_id, "status": "started"}

@router.get("/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]
