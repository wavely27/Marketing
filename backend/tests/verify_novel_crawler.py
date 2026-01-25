import asyncio
import logging
import sys
import os

# 添加 backend 目录到 path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.novel_service import novel_service

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    try:
        # 1. 搜索
        keyword = "天眼风水师"
        logger.info(f"正在搜索: {keyword}")
        novels = await novel_service.search_novel(keyword)
        
        if not novels:
            logger.warning("搜索未找到结果，使用 fallback 小说 ID")
            novel = {
                'novel_id': '7326876179149898302',
                'title': '天眼风水师 (fallback)',
                'author': '未知',
                'chapters': 0
            }
        else:
            novel = novels[0]
            logger.info(f"找到小说: {novel['title']} (ID: {novel['novel_id']})")
        
        logger.info(f"使用小说: {novel['title']} (ID: {novel['novel_id']})")
        
        # 2. 爬取第一章
        logger.info("开始爬取第1章...")
        chapters = await novel_service.crawl_chapters(novel['novel_id'], start=1, end=1)
        
        if not chapters:
            logger.error("爬取失败，未返回章节")
            return
            
        chapter = chapters[0]
        logger.info(f"爬取成功: {chapter['title']}")
        logger.info("-" * 50)
        logger.info(f"内容预览 (前500字):\n{chapter['content'][:500]}")
        logger.info("-" * 50)
        
        # 检查是否有乱码或未解码的字符 (简单的启发式检查)
        # PUA 区域: 0xE000-0xF8FF
        has_pua = any(0xE3E8 <= ord(c) <= 0xE55B for c in chapter['content'])
        if has_pua:
            logger.error("检测到未解码的 PUA 字符！字体反爬破解可能失效。")
        else:
            logger.info("未检测到 PUA 字符，解码似乎成功。")
            
    except Exception as e:
        logger.error(f"发生错误: {e}")
    finally:
        await novel_service.close()

if __name__ == "__main__":
    asyncio.run(main())
