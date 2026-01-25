from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.services.novel_service import novel_service
from app.models.novel import NovelMetadata, ChapterData, novel_file_manager
import uuid
import asyncio
from datetime import datetime
from collections import OrderedDict
from threading import Lock

router = APIRouter()

class CrawlRequest(BaseModel):
    novel_name: str

class CrawlResponse(BaseModel):
    task_id: str
    status: str

# 任务管理（复用 workflow 模式）
MAX_TASKS = 1000
tasks = OrderedDict()
tasks_lock = Lock()

def cleanup_old_tasks():
    """清理最旧的任务"""
    with tasks_lock:
        while len(tasks) > MAX_TASKS:
            oldest_task_id = next(iter(tasks))
            tasks.pop(oldest_task_id)

async def process_crawl(task_id: str, novel_name: str):
    def add_log(msg: str):
        with tasks_lock:
            if task_id not in tasks:
                return
            if "logs" not in tasks[task_id]:
                tasks[task_id]["logs"] = []
            tasks[task_id]["logs"].append({
                "timestamp": datetime.now().isoformat(),
                "message": msg
            })
        print(f"[{task_id}] {msg}")
    
    with tasks_lock:
        tasks[task_id] = {"status": "processing", "logs": []}
    
    try:
        add_log(f"🔍 搜索小说: {novel_name}")
        
        # 1. 搜索小说
        search_results = await novel_service.search_novel(novel_name)
        if not search_results:
            add_log(f"❌ 未找到小说: {novel_name}")
            with tasks_lock:
                tasks[task_id]["status"] = "failed"
                tasks[task_id]["error"] = "小说不存在"
            return
        
        novel_info = search_results[0]  # 取最相似的
        novel_id = novel_info["novel_id"]
        add_log(f"✅ 找到小说: {novel_info['title']} (作者: {novel_info['author']})")
        add_log(f"📖 总章节数: {novel_info['total_chapters']}")
        
        # 2. 爬取 100 章
        total_to_crawl = min(100, novel_info['total_chapters'])
        add_log(f"🚀 开始爬取前 {total_to_crawl} 章...")
        
        chapters = await novel_service.crawl_chapters(novel_id, 1, total_to_crawl)
        add_log(f"✅ 爬取完成，共 {len(chapters)} 章")
        
        # 3. 保存元数据
        add_log(f"💾 保存元数据...")
        metadata = NovelMetadata(
            novel_id=novel_id,
            title=novel_info['title'],
            author=novel_info['author'],
            total_chapters=novel_info['total_chapters'],
            crawled_chapters=len(chapters),
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat()
        )
        novel_file_manager.save_novel_metadata(metadata)
        add_log(f"✅ 元数据已保存")
        
        # 4. 分批保存 Markdown 文件（每 20 章一个文件）
        add_log(f"📝 开始保存章节文件...")
        chapter_objects = [ChapterData(**ch) if isinstance(ch, dict) else ch for ch in chapters]
        num_batches = (len(chapter_objects) + 19) // 20  # 向上取整
        for batch_num in range(1, num_batches + 1):
            start_idx = (batch_num - 1) * 20
            end_idx = min(batch_num * 20, len(chapter_objects))
            batch_chapters = chapter_objects[start_idx:end_idx]
            
            novel_file_manager.save_chapters_batch(novel_id, batch_chapters, batch_num)
            add_log(f"✅ 批次 {batch_num}/{num_batches} 已保存 (章节 {batch_chapters[0].chapter_num}-{batch_chapters[-1].chapter_num})")
        
        add_log(f"🎉 任务完成！共保存 {num_batches} 个文件")
        
        with tasks_lock:
            tasks[task_id]["status"] = "completed"
            tasks[task_id]["novel_id"] = novel_id
            tasks[task_id]["metadata"] = metadata.model_dump()
    
    except Exception as e:
        error_msg = f"❌ 爬取失败: {str(e)}"
        add_log(error_msg)
        with tasks_lock:
            tasks[task_id]["status"] = "failed"
            tasks[task_id]["error"] = str(e)
    finally:
        cleanup_old_tasks()

@router.post("/crawl")
async def crawl_novel(request: CrawlRequest, background_tasks: BackgroundTasks):
    """启动小说爬取任务"""
    task_id = str(uuid.uuid4())
    
    with tasks_lock:
        tasks[task_id] = {"status": "pending", "logs": []}
    
    background_tasks.add_task(process_crawl, task_id, request.novel_name)
    
    return {"task_id": task_id, "status": "started"}

@router.get("/status/{task_id}")
async def get_crawl_status(task_id: str):
    """查询爬取任务状态"""
    with tasks_lock:
        if task_id not in tasks:
            raise HTTPException(status_code=404, detail="Task not found")
        return tasks[task_id]

@router.get("/list")
async def get_novel_list():
    """获取所有已爬取小说列表"""
    novels = novel_file_manager.get_novel_list()
    return {"novels": [n.model_dump() for n in novels]}

@router.get("/{novel_id}/content")
async def get_novel_content(novel_id: str, start_chapter: int = 1, end_chapter: int | None = None):
    """获取小说内容（供 AI 使用）"""
    try:
        content = novel_file_manager.get_novel_content(novel_id, start_chapter, end_chapter)
        return {"novel_id": novel_id, "content": content}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
