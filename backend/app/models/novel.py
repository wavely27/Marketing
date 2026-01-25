"""
小说数据模型和文件管理工具
"""
import os
import json
import logging
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)


class NovelMetadata(BaseModel):
    """小说元数据"""
    novel_id: str = Field(..., description="小说唯一标识")
    title: str = Field(..., description="小说标题")
    author: str = Field(..., description="小说作者")
    total_chapters: int = Field(..., description="总章节数")
    crawled_chapters: int = Field(default=0, description="已爬取章节数")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="创建时间")
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="更新时间")

    class Config:
        json_schema_extra = {
            "example": {
                "novel_id": "novel_001",
                "title": "示例小说",
                "author": "作者名",
                "total_chapters": 100,
                "crawled_chapters": 50,
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-02T00:00:00"
            }
        }


class ChapterData(BaseModel):
    """章节数据"""
    chapter_num: int = Field(..., description="章节号")
    title: str = Field(..., description="章节标题")
    content: str = Field(..., description="章节内容")

    class Config:
        json_schema_extra = {
            "example": {
                "chapter_num": 1,
                "title": "开篇",
                "content": "章节内容..."
            }
        }


class NovelFileManager:
    """小说文件管理工具类"""

    def __init__(self):
        """初始化文件管理器"""
        self.novels_dir = os.path.join(settings.OUTPUT_DIR, "novels")
        try:
            os.makedirs(self.novels_dir, exist_ok=True)
            logger.info(f"小说存储目录已初始化: {self.novels_dir}")
        except OSError as e:
            logger.error(f"创建小说存储目录失败: {e}")
            raise

    def save_novel_metadata(self, metadata: NovelMetadata) -> bool:
        """
        保存小说元数据到 JSON 文件

        Args:
            metadata: NovelMetadata 对象

        Returns:
            bool: 保存成功返回 True，失败返回 False
        """
        try:
            novel_dir = os.path.join(self.novels_dir, metadata.novel_id)
            os.makedirs(novel_dir, exist_ok=True)

            metadata_file = os.path.join(novel_dir, "metadata.json")
            
            # 更新 updated_at 时间
            metadata.updated_at = datetime.now().isoformat()
            
            with open(metadata_file, "w", encoding="utf-8") as f:
                json.dump(metadata.model_dump(), f, ensure_ascii=False, indent=2)
            
            logger.info(f"小说元数据已保存: {metadata.novel_id}")
            return True
        except IOError as e:
            logger.error(f"保存小说元数据失败 ({metadata.novel_id}): {e}")
            return False
        except Exception as e:
            logger.error(f"保存小说元数据时发生未知错误 ({metadata.novel_id}): {e}")
            return False

    def save_chapters_batch(self, novel_id: str, chapters: List[ChapterData], batch_num: int) -> bool:
        """
        保存章节批次为 Markdown 文件

        每 20 章保存为一个文件。例如：
        - batch 1 = 章节 1-20 -> chapters_001-020.md
        - batch 2 = 章节 21-40 -> chapters_021-040.md

        Args:
            novel_id: 小说 ID
            chapters: 章节数据列表
            batch_num: 批次号（1, 2, 3...）

        Returns:
            bool: 保存成功返回 True，失败返回 False
        """
        try:
            if not chapters:
                logger.warning(f"章节列表为空 ({novel_id}, batch {batch_num})")
                return False

            novel_dir = os.path.join(self.novels_dir, novel_id)
            os.makedirs(novel_dir, exist_ok=True)

            # 计算章节范围
            start_chapter = (batch_num - 1) * 20 + 1
            end_chapter = min(batch_num * 20, chapters[-1].chapter_num)

            # 文件名格式: chapters_001-020.md
            filename = f"chapters_{start_chapter:03d}-{end_chapter:03d}.md"
            filepath = os.path.join(novel_dir, filename)

            # 生成 Markdown 内容
            content = f"# 章节 {start_chapter}-{end_chapter}\n\n"
            for chapter in chapters:
                content += f"## 第 {chapter.chapter_num} 章 - {chapter.title}\n\n"
                content += f"{chapter.content}\n\n"
                content += "---\n\n"

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

            logger.info(f"章节批次已保存: {novel_id} (batch {batch_num}, 章节 {start_chapter}-{end_chapter})")
            return True
        except IOError as e:
            logger.error(f"保存章节批次失败 ({novel_id}, batch {batch_num}): {e}")
            return False
        except Exception as e:
            logger.error(f"保存章节批次时发生未知错误 ({novel_id}, batch {batch_num}): {e}")
            return False

    def get_novel_list(self) -> List[NovelMetadata]:
        """
        获取所有已爬取小说列表

        Returns:
            List[NovelMetadata]: 小说元数据列表
        """
        novels = []
        try:
            if not os.path.exists(self.novels_dir):
                logger.warning(f"小说存储目录不存在: {self.novels_dir}")
                return novels

            for novel_id in os.listdir(self.novels_dir):
                metadata_file = os.path.join(self.novels_dir, novel_id, "metadata.json")
                if os.path.exists(metadata_file):
                    try:
                        with open(metadata_file, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            novels.append(NovelMetadata(**data))
                    except (json.JSONDecodeError, ValueError) as e:
                        logger.error(f"解析小说元数据失败 ({novel_id}): {e}")
                        continue
            
            logger.info(f"获取小说列表成功，共 {len(novels)} 部小说")
            return novels
        except OSError as e:
            logger.error(f"读取小说列表失败: {e}")
            return novels

    def get_novel_content(
        self, 
        novel_id: str, 
        start_chapter: int = 1, 
        end_chapter: Optional[int] = None
    ) -> str:
        """
        读取小说内容（供 AI 使用）

        返回指定章节范围的 Markdown 内容。如果 end_chapter 为 None，
        则返回所有内容。

        Args:
            novel_id: 小说 ID
            start_chapter: 起始章节号（默认 1）
            end_chapter: 结束章节号（默认 None，表示所有）

        Returns:
            str: 小说内容（Markdown 格式）

        Raises:
            FileNotFoundError: 小说不存在
        """
        try:
            novel_dir = os.path.join(self.novels_dir, novel_id)
            if not os.path.exists(novel_dir):
                raise FileNotFoundError(f"小说不存在: {novel_id}")

            # 读取所有 Markdown 文件并拼接
            content = ""
            md_files = sorted([f for f in os.listdir(novel_dir) if f.endswith(".md")])
            
            if not md_files:
                logger.warning(f"小说没有内容文件: {novel_id}")
                return ""

            for md_file in md_files:
                filepath = os.path.join(novel_dir, md_file)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        content += f.read() + "\n\n"
                except IOError as e:
                    logger.error(f"读取章节文件失败 ({md_file}): {e}")
                    continue

            logger.info(f"小说内容已读取: {novel_id} ({len(md_files)} 个文件)")
            return content
        except FileNotFoundError as e:
            logger.error(f"小说不存在: {e}")
            raise
        except OSError as e:
            logger.error(f"读取小说内容失败 ({novel_id}): {e}")
            raise

    def delete_novel(self, novel_id: str) -> bool:
        """
        删除小说及其所有文件

        Args:
            novel_id: 小说 ID

        Returns:
            bool: 删除成功返回 True，失败返回 False
        """
        try:
            novel_dir = os.path.join(self.novels_dir, novel_id)
            if not os.path.exists(novel_dir):
                logger.warning(f"小说不存在，无需删除: {novel_id}")
                return False

            import shutil
            shutil.rmtree(novel_dir)
            logger.info(f"小说已删除: {novel_id}")
            return True
        except OSError as e:
            logger.error(f"删除小说失败 ({novel_id}): {e}")
            return False

    def get_novel_stats(self, novel_id: str) -> Optional[dict]:
        """
        获取小说统计信息

        Args:
            novel_id: 小说 ID

        Returns:
            dict: 包含文件数、总大小等信息，小说不存在返回 None
        """
        try:
            novel_dir = os.path.join(self.novels_dir, novel_id)
            if not os.path.exists(novel_dir):
                logger.warning(f"小说不存在: {novel_id}")
                return None

            md_files = [f for f in os.listdir(novel_dir) if f.endswith(".md")]
            total_size = 0
            for md_file in md_files:
                filepath = os.path.join(novel_dir, md_file)
                total_size += os.path.getsize(filepath)

            stats = {
                "novel_id": novel_id,
                "file_count": len(md_files),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2)
            }
            return stats
        except OSError as e:
            logger.error(f"获取小说统计信息失败 ({novel_id}): {e}")
            return None


# 全局实例
novel_file_manager = NovelFileManager()
