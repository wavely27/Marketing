from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.core.config import settings
from app.services.llm_service import llm_service
from app.services.image_service import image_service
from app.services.audio_service import audio_service
from app.services.video_service import video_service
from app.models.cost import APIUsage, ImageUsage, AudioUsage
import uuid
import os
import time
import asyncio
from datetime import datetime
from collections import OrderedDict
from threading import Lock

router = APIRouter()

class WorkflowRequest(BaseModel):
    novel_text: str

class WorkflowResponse(BaseModel):
    task_id: str
    status: str

# 使用 OrderedDict 替代普通字典，支持按插入顺序清理
MAX_TASKS = 1000
tasks = OrderedDict()
tasks_lock = Lock()

def cleanup_old_tasks():
    """清理最旧的任务，保持任务数在限制内"""
    with tasks_lock:
        while len(tasks) > MAX_TASKS:
            oldest_task_id = next(iter(tasks))
            removed = tasks.pop(oldest_task_id)
            print(f"[CLEANUP] Removed old task: {oldest_task_id}")

async def process_workflow(task_id: str, novel_text: str):
    def add_log(msg: str, details: dict | None = None):
        """添加日志到任务状态，可选附加详细信息"""
        with tasks_lock:
            if task_id not in tasks:
                return
            if "logs" not in tasks[task_id]:
                tasks[task_id]["logs"] = []
            
            log_entry: dict = {
                "timestamp": datetime.now().isoformat(),
                "message": msg
            }
            
            if details:
                log_entry["details"] = details
            
            tasks[task_id]["logs"].append(log_entry)
        print(f"[{task_id}] {msg}")
    
    with tasks_lock:
        tasks[task_id] = {"status": "processing", "step": "script_generation", "logs": []}
    timestamp = int(time.time())
    
    image_usages: list[ImageUsage] = []
    audio_usages: list[AudioUsage] = []
    
    try:
        add_log("📝 开始生成脚本...")
        script, llm_usage = await asyncio.to_thread(llm_service.generate_script, novel_text)
        
        with tasks_lock:
            tasks[task_id]["script"] = script
            tasks[task_id]["step"] = "asset_generation"
        
        scenes = script.get("scenes", [])
        add_log(f"✅ 脚本生成完成，共 {len(scenes)} 个分镜")
        
        scene_videos = []
        
        for i, scene in enumerate(scenes):
            scene_id = scene.get("scene_id", i)
            add_log(f"🎬 开始处理第 {i+1}/{len(scenes)} 个分镜...")
            
            # 生成图片
            prompt = scene["image_prompt"]["positive"]
            negative_prompt = scene["image_prompt"].get("negative", "")
            add_log(f"  🖼️  生成图片...", details={
                "type": "image_prompt",
                "positive": prompt,
                "negative": negative_prompt
            })
            img_filename = f"{task_id}_{timestamp}_scene_{scene_id}.png"
            img_path, img_usage = await asyncio.to_thread(image_service.generate_image, prompt, img_filename)
            image_usages.append(img_usage)
            add_log(f"  ✅ 图片生成完成")
            
            # 生成音频
            text = scene["narration"]["text"]
            emotion = scene["narration"].get("emotion", "calm")
            add_log(f"  🔊 生成语音（{len(text)} 字）...", details={
                "type": "narration",
                "text": text,
                "emotion": emotion
            })
            voice = "sambert-zhihao-v1"
            audio_filename = f"{task_id}_{timestamp}_scene_{scene_id}.mp3"
            audio_path, aud_usage = await asyncio.to_thread(audio_service.generate_audio, text, voice, audio_filename)
            audio_usages.append(aud_usage)
            add_log(f"  ✅ 语音合成完成")
            
            # 合成场景视频
            add_log(f"  🎥 合成视频...")
            duration = scene.get("duration", 10.0)
            video_filename = f"{task_id}_{timestamp}_scene_{scene_id}.mp4"
            video_path = await asyncio.to_thread(video_service.create_scene_video, img_path, audio_path, text, duration, video_filename)
            scene_videos.append(video_path)
            add_log(f"✅ 第 {i+1}/{len(scenes)} 个分镜完成")
        
        with tasks_lock:
            tasks[task_id]["step"] = "video_concatenation"
        
        add_log(f"🎞️  拼接 {len(scene_videos)} 个视频片段...")
        final_filename = f"{task_id}_{timestamp}_final.mp4"
        final_path = await asyncio.to_thread(video_service.concat_videos, scene_videos, final_filename)
        add_log("✅ 视频拼接完成")
        
        relative_path = os.path.relpath(final_path, settings.OUTPUT_DIR)
        video_url = f"/static/{relative_path}"
        
        api_usage = APIUsage(
            llm=llm_usage,
            images=image_usages,
            audios=audio_usages
        )
        
        with tasks_lock:
            tasks[task_id]["status"] = "completed"
            tasks[task_id]["result_video"] = video_url
            tasks[task_id]["usage"] = api_usage.model_dump()
        
        add_log(f"🎉 任务完成！视频已生成")
        
    except Exception as e:
        error_msg = f"❌ 生成失败: {str(e)}"
        add_log(error_msg)
        with tasks_lock:
            tasks[task_id]["status"] = "failed"
            tasks[task_id]["error"] = str(e)
    finally:
        cleanup_old_tasks()

@router.post("/start")
async def start_workflow(request: WorkflowRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    
    with tasks_lock:
        tasks[task_id] = {"status": "pending", "logs": []}
    
    background_tasks.add_task(process_workflow, task_id, request.novel_text)
    
    return {"task_id": task_id, "status": "started"}

@router.get("/status/{task_id}")
async def get_status(task_id: str):
    with tasks_lock:
        if task_id not in tasks:
            raise HTTPException(status_code=404, detail="Task not found")
        return tasks[task_id]
