# NovelService 使用指南

## 概述

`NovelService` 是一个异步爬虫服务，用于从番茄小说网站爬取小说信息和章节内容。

## 功能特性

- ✅ **搜索小说**：支持关键词搜索，返回匹配的小说列表
- ✅ **爬取章节**：支持指定范围爬取章节内容
- ✅ **获取小说信息**：获取小说的详细信息（标题、作者、描述等）
- ✅ **反爬措施**：
  - 随机 User-Agent 轮换
  - 请求间延迟（0.5-1.5 秒）
  - 正确的 Referer 头
- ✅ **错误处理**：完善的异常处理和日志记录
- ✅ **智能匹配**：使用 `difflib.SequenceMatcher` 进行相似度匹配

## 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖：
- `httpx>=0.24.0` - 异步 HTTP 客户端
- `beautifulsoup4>=4.12.0` - HTML 解析

## 使用示例

### 1. 搜索小说

```python
import asyncio
from app.services.novel_service import novel_service

async def search_example():
    try:
        # 搜索小说
        results = await novel_service.search_novel('斗破苍穹')
        
        for novel in results:
            print(f"标题: {novel['title']}")
            print(f"作者: {novel['author']}")
            print(f"小说ID: {novel['novel_id']}")
            print(f"章节数: {novel['chapters']}")
            print("---")
    
    except Exception as e:
        print(f"搜索失败: {e}")
    
    finally:
        await novel_service.close()

# 运行
asyncio.run(search_example())
```

### 2. 爬取章节内容

```python
import asyncio
from app.services.novel_service import novel_service

async def crawl_example():
    try:
        # 爬取第 1-10 章
        chapters = await novel_service.crawl_chapters(
            novel_id='novel_123',
            start=1,
            end=10
        )
        
        for chapter in chapters:
            print(f"第 {chapter['chapter_num']} 章: {chapter['title']}")
            print(f"内容长度: {len(chapter['content'])} 字")
            print("---")
    
    except ValueError as e:
        print(f"参数错误: {e}")
    except Exception as e:
        print(f"爬取失败: {e}")
    
    finally:
        await novel_service.close()

# 运行
asyncio.run(crawl_example())
```

### 3. 获取小说详细信息

```python
import asyncio
from app.services.novel_service import novel_service

async def get_info_example():
    try:
        # 获取小说信息
        info = await novel_service.get_novel_info('novel_123')
        
        print(f"标题: {info['title']}")
        print(f"作者: {info['author']}")
        print(f"描述: {info['description']}")
        print(f"总章节数: {info['chapters']}")
    
    except Exception as e:
        print(f"获取信息失败: {e}")
    
    finally:
        await novel_service.close()

# 运行
asyncio.run(get_info_example())
```

## API 文档

### `search_novel(keyword: str) -> List[Dict]`

搜索小说。

**参数：**
- `keyword` (str): 搜索关键词

**返回：**
```python
[
    {
        "novel_id": "xxx",
        "title": "小说标题",
        "author": "作者名",
        "chapters": 100,
        "url": "https://..."
    },
    ...
]
```

**异常：**
- `httpx.TimeoutException`: 请求超时
- `httpx.RequestError`: 网络错误
- `Exception`: 其他错误

### `crawl_chapters(novel_id: str, start: int = 1, end: int = 10) -> List[Dict]`

爬取指定范围的章节内容。

**参数：**
- `novel_id` (str): 小说 ID
- `start` (int): 起始章节号（从 1 开始），默认 1
- `end` (int): 结束章节号（包含），默认 10

**返回：**
```python
[
    {
        "chapter_num": 1,
        "title": "第一章 标题",
        "content": "章节内容...",
        "url": "https://..."
    },
    ...
]
```

**异常：**
- `ValueError`: 参数无效（start < 1, end < start, 或范围 > 100）
- `httpx.TimeoutException`: 请求超时
- `httpx.RequestError`: 网络错误
- `Exception`: 小说不存在或其他错误

### `get_novel_info(novel_id: str) -> Dict`

获取小说详细信息。

**参数：**
- `novel_id` (str): 小说 ID

**返回：**
```python
{
    "novel_id": "xxx",
    "title": "小说标题",
    "author": "作者名",
    "description": "小说描述",
    "chapters": 100,
    "url": "https://..."
}
```

**异常：**
- `httpx.TimeoutException`: 请求超时
- `httpx.RequestError`: 网络错误
- `Exception`: 小说不存在或其他错误

## 错误处理

### 常见错误

| 错误 | 原因 | 解决方案 |
|------|------|--------|
| `ValueError: 章节范围无效` | start < 1 或 end < start | 检查参数范围 |
| `ValueError: 单次最多爬取 100 章` | 请求范围过大 | 分批爬取 |
| `httpx.TimeoutException` | 请求超时 | 增加超时时间或重试 |
| `Exception: 小说不存在` | 小说 ID 错误 | 验证小说 ID |
| `Exception: 网络连接失败` | 网络问题 | 检查网络连接 |

## 最佳实践

### 1. 使用上下文管理器

```python
import asyncio
from app.services.novel_service import NovelService

async def main():
    service = NovelService()
    try:
        results = await service.search_novel('斗破苍穹')
        # 处理结果
    finally:
        await service.close()

asyncio.run(main())
```

### 2. 批量爬取章节

```python
async def crawl_all_chapters(novel_id: str, total_chapters: int):
    service = NovelService()
    all_chapters = []
    
    try:
        # 每次爬取 50 章
        for start in range(1, total_chapters + 1, 50):
            end = min(start + 49, total_chapters)
            chapters = await service.crawl_chapters(novel_id, start, end)
            all_chapters.extend(chapters)
            print(f"已爬取 {len(all_chapters)} 章")
    
    finally:
        await service.close()
    
    return all_chapters
```

### 3. 错误重试

```python
import asyncio
from app.services.novel_service import NovelService

async def search_with_retry(keyword: str, max_retries: int = 3):
    service = NovelService()
    
    for attempt in range(max_retries):
        try:
            results = await service.search_novel(keyword)
            return results
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 指数退避
                print(f"重试 {attempt + 1}/{max_retries}，等待 {wait_time} 秒...")
                await asyncio.sleep(wait_time)
            else:
                raise
    
    finally:
        await service.close()
```

## 性能考虑

- **请求延迟**：默认 0.5-1.5 秒，可根据需要调整 `min_delay` 和 `max_delay`
- **连接池**：使用 httpx 的连接池管理，最多 5 个连接
- **超时设置**：默认 30 秒，可在创建会话时修改
- **内容限制**：单章内容限制为 5000 字符，防止内存溢出

## 日志记录

服务使用 Python 的 `logging` 模块记录日志：

```python
import logging

# 启用调试日志
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('app.services.novel_service')
```

## 注意事项

⚠️ **重要提示：**

1. **遵守网站条款**：使用本服务时请遵守番茄小说网的服务条款和 robots.txt
2. **合理爬取**：不要过度爬取，避免对网站造成压力
3. **反爬措施**：网站可能会更新反爬措施，需要定期维护
4. **法律合规**：确保爬取的内容使用符合法律规定

## 故障排除

### 问题：搜索返回空结果

**原因：** 网站结构变化或网络问题

**解决方案：**
1. 检查网络连接
2. 验证关键词是否正确
3. 查看日志输出
4. 尝试直接访问网站

### 问题：爬取超时

**原因：** 网络慢或网站响应慢

**解决方案：**
1. 增加超时时间
2. 检查网络连接
3. 减少并发请求
4. 稍后重试

### 问题：获取 404 错误

**原因：** 小说 ID 错误或小说已删除

**解决方案：**
1. 验证小说 ID
2. 通过搜索获取正确的 ID
3. 检查小说是否仍然存在

## 许可证

本服务仅供学习和研究使用。
