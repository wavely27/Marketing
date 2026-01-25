# NovelService 快速参考

## 导入
```python
from app.services.novel_service import novel_service
import asyncio
```

## 搜索小说
```python
async def search():
    results = await novel_service.search_novel('斗破苍穹')
    for novel in results:
        print(f"{novel['title']} - {novel['author']}")

asyncio.run(search())
```

## 爬取章节
```python
async def crawl():
    chapters = await novel_service.crawl_chapters(
        novel_id='novel_123',
        start=1,
        end=10
    )
    for ch in chapters:
        print(f"第{ch['chapter_num']}章: {ch['title']}")

asyncio.run(crawl())
```

## 获取小说信息
```python
async def get_info():
    info = await novel_service.get_novel_info('novel_123')
    print(f"标题: {info['title']}")
    print(f"作者: {info['author']}")
    print(f"章节: {info['chapters']}")

asyncio.run(get_info())
```

## 完整示例
```python
import asyncio
from app.services.novel_service import novel_service

async def main():
    try:
        # 1. 搜索
        results = await novel_service.search_novel('斗破苍穹')
        if not results:
            print("未找到小说")
            return
        
        novel = results[0]
        print(f"找到: {novel['title']}")
        
        # 2. 获取信息
        info = await novel_service.get_novel_info(novel['novel_id'])
        print(f"总章节: {info['chapters']}")
        
        # 3. 爬取章节
        chapters = await novel_service.crawl_chapters(
            novel['novel_id'],
            start=1,
            end=5
        )
        print(f"爬取了 {len(chapters)} 章")
        
        for ch in chapters:
            print(f"  {ch['title']}: {len(ch['content'])} 字")
    
    except Exception as e:
        print(f"错误: {e}")
    
    finally:
        await novel_service.close()

asyncio.run(main())
```

## 错误处理
```python
async def safe_search():
    try:
        results = await novel_service.search_novel('斗破苍穹')
    except ValueError as e:
        print(f"参数错误: {e}")
    except Exception as e:
        print(f"搜索失败: {e}")
    finally:
        await novel_service.close()

asyncio.run(safe_search())
```

## 批量爬取
```python
async def crawl_all(novel_id, total_chapters):
    all_chapters = []
    for start in range(1, total_chapters + 1, 50):
        end = min(start + 49, total_chapters)
        chapters = await novel_service.crawl_chapters(
            novel_id, start, end
        )
        all_chapters.extend(chapters)
        print(f"已爬取 {len(all_chapters)} 章")
    
    await novel_service.close()
    return all_chapters

# 使用
chapters = asyncio.run(crawl_all('novel_123', 500))
```

## 重试机制
```python
async def search_with_retry(keyword, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await novel_service.search_novel(keyword)
        except Exception as e:
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                print(f"重试 {attempt + 1}/{max_retries}，等待 {wait}s...")
                await asyncio.sleep(wait)
            else:
                raise
        finally:
            if attempt == max_retries - 1:
                await novel_service.close()

results = asyncio.run(search_with_retry('斗破苍穹'))
```

## 常见错误

| 错误 | 解决方案 |
|------|--------|
| `ValueError: 章节范围无效` | 检查 start >= 1 且 end >= start |
| `ValueError: 单次最多爬取 100 章` | 分批爬取，每次最多 100 章 |
| `httpx.TimeoutException` | 增加超时或重试 |
| `Exception: 小说不存在` | 验证小说 ID |
| `Exception: 网络连接失败` | 检查网络连接 |

## 配置调整

```python
# 修改延迟时间
novel_service.min_delay = 1.0
novel_service.max_delay = 2.0

# 创建新实例
from app.services.novel_service import NovelService
service = NovelService()
service.min_delay = 0.3
service.max_delay = 0.8
```

## 日志启用

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('app.services.novel_service')

# 现在会输出详细日志
```

## 性能提示

- 使用 `asyncio.gather()` 并发多个搜索
- 分批爬取大量章节
- 调整 `min_delay` 和 `max_delay` 平衡速度和反爬
- 使用连接池复用 HTTP 连接

## 最佳实践

✅ 总是在 finally 中调用 `close()`
✅ 使用 try-except 处理异常
✅ 分批爬取大量数据
✅ 遵守网站 robots.txt
✅ 不要过度爬取

---

更多信息见: `NOVEL_SERVICE_USAGE.md`
