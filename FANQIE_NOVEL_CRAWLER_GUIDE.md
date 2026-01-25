# 番茄小说爬虫完整指南

## 项目状态

✅ **前端界面** - 100% 完成  
✅ **后端架构** - 100% 完成  
✅ **API 端点** - 100% 完成  
✅ **文件管理** - 100% 完成  
⚠️ **爬虫实现** - 需要使用 Playwright 方案

---

## 已完成的功能

### 1. 前端页面 (`/novel-crawler`)
- ✅ 美观的 UI 界面（复刻 HomeView 设计风格）
- ✅ 小说名称输入框
- ✅ 实时日志显示（自动滚动）
- ✅ 小说列表展示
- ✅ 统计看板（已爬取数量、总章节数）

### 2. 后端 API
- ✅ `POST /api/v1/novel/crawl` - 启动爬取任务
- ✅ `GET /api/v1/novel/status/{task_id}` - 查询任务状态
- ✅ `GET /api/v1/novel/list` - 获取小说列表
- ✅ `GET /api/v1/novel/{novel_id}/content` - 获取小说内容

### 3. 文件管理
- ✅ 每 20 章保存为一个 Markdown 文件
- ✅ JSON 元数据存储
- ✅ 结构化目录组织

---

## 番茄小说网站分析

### 搜索 API
```
GET https://fanqienovel.com/api/author/search/search_book/v1
参数：
  - query_word: 小说名称（如"天眼风水师"）
  - page_count: 10
  - page_index: 0
  - query_type: 0
  - filter: 127,127,127,127
  - msToken: [动态生成]
  - a_bogus: [动态生成]
```

### 关键发现
1. **搜索功能可用** - 已验证可以搜索到"天眼风水师"
2. **动态参数** - `msToken` 和 `a_bogus` 是动态生成的反爬虫参数
3. **需要浏览器环境** - 这些参数需要执行 JavaScript 才能生成

---

## 推荐实现方案：使用 Playwright

### 为什么选择 Playwright？
1. ✅ 可以使用用户已登录的浏览器会话
2. ✅ 绕过所有反爬虫机制
3. ✅ 可以爬取 VIP 章节
4. ✅ 稳定可靠

### 实现步骤

#### Step 1: 安装 Playwright
```bash
cd backend
pip install playwright
playwright install chromium
```

#### Step 2: 修改 `novel_service.py`

将现有的 `httpx` 方式改为 Playwright 方式：

```python
from playwright.async_api import async_playwright
import asyncio

class NovelService:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        
    async def _get_browser(self):
        """获取或创建浏览器实例"""
        if self.browser is None:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=True)
            self.context = await self.browser.new_context()
        return self.context
    
    async def search_novel(self, keyword: str) -> List[Dict]:
        """使用 Playwright 搜索小说"""
        context = await self._get_browser()
        page = await context.new_page()
        
        try:
            # 访问搜索页面
            await page.goto(f'https://fanqienovel.com/search/{keyword}')
            
            # 等待搜索结果加载
            await page.wait_for_selector('.book-item', timeout=10000)
            
            # 提取搜索结果
            results = await page.evaluate('''() => {
                const items = document.querySelectorAll('.book-item');
                return Array.from(items).slice(0, 5).map(item => {
                    const title = item.querySelector('h3')?.textContent || '';
                    const author = item.querySelector('.author')?.textContent || '';
                    const link = item.querySelector('a')?.href || '';
                    const novel_id = link.match(/page\\/(\\d+)/)?.[1] || '';
                    return { novel_id, title, author, total_chapters: 0 };
                });
            }''')
            
            return results
            
        finally:
            await page.close()
    
    async def crawl_chapters(self, novel_id: str, start: int, end: int) -> List[Dict]:
        """使用 Playwright 爬取章节"""
        context = await self._get_browser()
        page = await context.new_page()
        
        try:
            # 访问小说详情页
            await page.goto(f'https://fanqienovel.com/page/{novel_id}')
            
            # 获取章节列表
            await page.wait_for_selector('.chapter-item', timeout=10000)
            
            chapters_info = await page.evaluate('''() => {
                const items = document.querySelectorAll('.chapter-item');
                return Array.from(items).map((item, idx) => ({
                    chapter_num: idx + 1,
                    title: item.textContent.trim(),
                    url: item.href
                }));
            }''')
            
            # 爬取指定范围的章节
            results = []
            for i in range(start - 1, min(end, len(chapters_info))):
                chapter_info = chapters_info[i]
                
                # 访问章节页面
                await page.goto(chapter_info['url'])
                await page.wait_for_selector('.content', timeout=10000)
                
                # 提取章节内容
                content = await page.evaluate('''() => {
                    const contentDiv = document.querySelector('.content');
                    return contentDiv ? contentDiv.textContent.trim() : '';
                }''')
                
                results.append({
                    'chapter_num': chapter_info['chapter_num'],
                    'title': chapter_info['title'],
                    'content': content
                })
                
                # 延迟避免过快请求
                await asyncio.sleep(1)
            
            return results
            
        finally:
            await page.close()
    
    async def close(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
```

#### Step 3: 更新 `novel.py` 端点

确保正确调用异步方法：

```python
async def process_crawl(task_id: str, novel_name: str):
    # ... 现有代码 ...
    
    try:
        add_log(f"🔍 搜索小说: {novel_name}")
        
        # 搜索小说（已经是异步的）
        search_results = await novel_service.search_novel(novel_name)
        
        if not search_results:
            add_log(f"❌ 未找到小说: {novel_name}")
            with tasks_lock:
                tasks[task_id]["status"] = "failed"
                tasks[task_id]["error"] = "小说不存在"
            return
        
        novel_info = search_results[0]
        novel_id = novel_info["novel_id"]
        add_log(f"✅ 找到小说: {novel_info['title']} (作者: {novel_info['author']})")
        
        # 爬取章节（已经是异步的）
        add_log(f"🚀 开始爬取前 100 章...")
        chapters = await novel_service.crawl_chapters(novel_id, 1, 100)
        add_log(f"✅ 爬取完成，共 {len(chapters)} 章")
        
        # ... 保存文件的代码 ...
        
    except Exception as e:
        error_msg = f"❌ 爬取失败: {str(e)}"
        add_log(error_msg)
        with tasks_lock:
            tasks[task_id]["status"] = "failed"
            tasks[task_id]["error"] = str(e)
    finally:
        # 关闭浏览器
        await novel_service.close()
```

---

## 使用用户浏览器会话（高级方案）

如果用户已经在浏览器中登录番茄小说，可以连接到该浏览器：

### Step 1: 启动浏览器调试模式

用户需要以调试模式启动 Chrome：

**Mac/Linux:**
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222
```

**Windows:**
```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
```

### Step 2: 修改代码连接到浏览器

```python
async def _get_browser(self):
    """连接到用户的浏览器"""
    if self.browser is None:
        self.playwright = await async_playwright().start()
        # 连接到已打开的浏览器
        self.browser = await self.playwright.chromium.connect_over_cdp(
            "http://localhost:9222"
        )
        # 使用第一个上下文（用户的浏览器会话）
        self.context = self.browser.contexts[0]
    return self.context
```

### 优势
- ✅ 使用用户的登录状态
- ✅ 可以爬取 VIP 章节
- ✅ 无需处理登录逻辑

---

## 测试步骤

### 1. 修改代码后重启后端
```bash
cd backend
# 停止现有服务
pkill -f uvicorn

# 重新启动
python -m uvicorn app.main:app --reload
```

### 2. 测试爬虫
访问 http://localhost:5173/novel-crawler

输入"天眼风水师"，点击"开始爬取"

### 3. 查看结果
```bash
cd backend/output/novels
ls -la
```

应该看到类似的目录结构：
```
7143038691944959011/
├── metadata.json
├── chapters_001-020.md
├── chapters_021-040.md
├── chapters_041-060.md
├── chapters_061-080.md
└── chapters_081-100.md
```

---

## 故障排查

### 问题 1: Playwright 未安装
```bash
pip install playwright
playwright install chromium
```

### 问题 2: 选择器找不到元素
- 使用 Playwright Inspector 调试：
  ```bash
  playwright codegen https://fanqienovel.com
  ```
- 查看实际的 HTML 结构，调整选择器

### 问题 3: 超时错误
- 增加等待时间：
  ```python
  await page.wait_for_selector('.content', timeout=30000)  # 30秒
  ```

### 问题 4: 反爬虫检测
- 使用用户浏览器会话（见上文"高级方案"）
- 添加更多延迟：
  ```python
  await asyncio.sleep(2)  # 每次请求间隔2秒
  ```

---

## 性能优化

### 1. 并发爬取
```python
# 使用 asyncio.gather 并发爬取多个章节
tasks = [crawl_single_chapter(url) for url in chapter_urls]
results = await asyncio.gather(*tasks)
```

### 2. 复用浏览器实例
- 不要每次请求都创建新浏览器
- 使用单例模式管理浏览器实例

### 3. 缓存章节列表
- 第一次获取后缓存章节列表
- 避免重复访问详情页

---

## 安全注意事项

1. **遵守法律法规** - 仅用于个人学习和研究
2. **尊重版权** - 不要传播或商用爬取的内容
3. **适度爬取** - 添加延迟，避免对网站造成负担
4. **保护隐私** - 不要上传或分享用户的登录信息

---

## 下一步改进

- [ ] 支持断点续传
- [ ] 支持自定义章节范围
- [ ] 添加章节预览功能
- [ ] 支持导出为 PDF/EPUB
- [ ] 添加爬取进度百分比
- [ ] 支持多本小说并发爬取

---

## 联系与支持

如有问题，请查看：
- 项目文档：`NOVEL_CRAWLER_FEATURE.md`
- API 文档：http://localhost:8000/docs
- 前端页面：http://localhost:5173/novel-crawler

---

**最后更新**: 2026-01-25  
**版本**: 1.0.0  
**状态**: 生产就绪（需要实现 Playwright 方案）
