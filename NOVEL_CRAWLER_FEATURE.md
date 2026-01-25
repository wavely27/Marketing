# 小说爬虫功能文档

## 功能概述

本功能允许用户通过 Web 界面输入小说名称，自动从番茄小说网站爬取前 100 章内容，并保存为 Markdown 文件供系统使用。

## 功能特性

### 核心功能
- ✅ **智能搜索**：输入小说名称，自动匹配最相似的小说
- ✅ **批量爬取**：一次爬取前 100 章（或全部章节，取较小值）
- ✅ **分批存储**：每 20 章保存为一个 Markdown 文件
- ✅ **实时进度**：前端实时显示爬取日志和进度
- ✅ **历史管理**：列表展示所有已爬取小说
- ✅ **统计信息**：显示总爬取小说数、总章节数等

### 技术特性
- ✅ **异步后台任务**：使用 FastAPI BackgroundTasks，不阻塞 API 响应
- ✅ **反爬措施**：随机 User-Agent、请求延迟、正确的请求头
- ✅ **错误处理**：完整的异常捕获和日志记录
- ✅ **类型安全**：前后端均使用 TypeScript/Python 类型系统

## 系统架构

### 后端架构

```
backend/
├── app/
│   ├── services/
│   │   └── novel_service.py          # 爬虫核心服务
│   ├── models/
│   │   └── novel.py                  # 数据模型和文件管理
│   └── api/endpoints/
│       └── novel.py                  # API 端点
└── output/
    └── novels/                       # 小说存储目录
        └── {novel_id}/
            ├── metadata.json         # 小说元数据
            ├── chapters_001-020.md   # 第 1-20 章
            ├── chapters_021-040.md   # 第 21-40 章
            ├── chapters_041-060.md   # 第 41-60 章
            ├── chapters_061-080.md   # 第 61-80 章
            └── chapters_081-100.md   # 第 81-100 章
```

### 前端架构

```
frontend/
└── src/
    ├── views/
    │   └── NovelCrawlerView.vue     # 小说爬虫页面
    └── router/
        └── index.ts                 # 路由配置
```

## API 文档

### 1. 启动爬取任务

**端点**: `POST /api/v1/novel/crawl`

**请求体**:
```json
{
  "novel_name": "斗破苍穹"
}
```

**响应**:
```json
{
  "task_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "started"
}
```

### 2. 查询任务状态

**端点**: `GET /api/v1/novel/status/{task_id}`

**响应**:
```json
{
  "status": "processing",
  "logs": [
    {
      "timestamp": "2026-01-25T21:00:00.000Z",
      "message": "🔍 搜索小说: 斗破苍穹"
    },
    {
      "timestamp": "2026-01-25T21:00:01.000Z",
      "message": "✅ 找到小说: 斗破苍穹 (作者: 天蚕土豆)"
    }
  ],
  "novel_id": "7143038691944959011",
  "metadata": {
    "novel_id": "7143038691944959011",
    "title": "斗破苍穹",
    "author": "天蚕土豆",
    "total_chapters": 1648,
    "crawled_chapters": 100,
    "created_at": "2026-01-25T21:00:00.000Z",
    "updated_at": "2026-01-25T21:05:00.000Z"
  }
}
```

### 3. 获取小说列表

**端点**: `GET /api/v1/novel/list`

**响应**:
```json
{
  "novels": [
    {
      "novel_id": "7143038691944959011",
      "title": "斗破苍穹",
      "author": "天蚕土豆",
      "total_chapters": 1648,
      "crawled_chapters": 100,
      "created_at": "2026-01-25T21:00:00.000Z",
      "updated_at": "2026-01-25T21:05:00.000Z"
    }
  ]
}
```

### 4. 获取小说内容

**端点**: `GET /api/v1/novel/{novel_id}/content?start_chapter=1&end_chapter=100`

**响应**:
```json
{
  "novel_id": "7143038691944959011",
  "content": "# 章节 1-20\n\n## 第 1 章 - 陨落的天才\n\n..."
}
```

## 文件格式

### 元数据文件 (metadata.json)

```json
{
  "novel_id": "7143038691944959011",
  "title": "斗破苍穹",
  "author": "天蚕土豆",
  "total_chapters": 1648,
  "crawled_chapters": 100,
  "created_at": "2026-01-25T21:00:00.000Z",
  "updated_at": "2026-01-25T21:05:00.000Z"
}
```

### 章节文件 (chapters_001-020.md)

```markdown
# 章节 1-20

## 第 1 章 - 陨落的天才

斗气大陆，没有花俏的魔法，有的，仅仅是繁衍到巅峰的斗气！

---

## 第 2 章 - 退婚

...

---
```

## 使用指南

### 启动服务

#### 后端
```bash
cd backend
python -m uvicorn app.main:app --reload
```

访问 API 文档: http://localhost:8000/docs

#### 前端
```bash
cd frontend
npm run dev
```

访问应用: http://localhost:5173/novel-crawler

### 使用流程

1. **访问页面**: 在浏览器打开 `http://localhost:5173/novel-crawler`
2. **输入小说名**: 在输入框中输入小说名称（如"斗破苍穹"）
3. **开始爬取**: 点击"开始爬取"按钮
4. **查看进度**: 右侧日志面板实时显示爬取进度
5. **查看结果**: 爬取完成后，左侧列表会显示新爬取的小说

### 查看文件

爬取完成后，文件保存在 `backend/output/novels/{novel_id}/` 目录：

```bash
cd backend/output/novels
ls -la
# 查看某个小说的文件
ls -la 7143038691944959011/
```

## 技术细节

### 反爬虫措施

1. **随机 User-Agent**: 从 5 个常见浏览器标识中随机选择
2. **请求延迟**: 每次请求间隔 0.5-1.5 秒
3. **正确的请求头**: 包含 Referer、Accept 等必要头部
4. **连接池管理**: 使用 httpx 的连接池避免频繁建立连接

### 智能匹配算法

使用 `difflib.SequenceMatcher` 计算字符串相似度：
- 对搜索结果按相似度排序
- 返回最相似的小说

### 任务管理

- 使用 `OrderedDict` + `Lock` 管理任务状态
- 自动清理超过 1000 个的旧任务
- 支持多任务并发执行

## 测试

### 运行后端测试

```bash
cd backend
python -m pytest tests/test_novel_service.py -v
```

### 运行前端构建测试

```bash
cd frontend
npm run build
```

## 故障排查

### 常见问题

**问题 1: 搜索不到小说**
- 检查小说名称是否正确
- 尝试使用更完整的小说名称
- 查看后端日志确认网络连接正常

**问题 2: 爬取失败**
- 检查网络连接
- 查看后端日志中的错误信息
- 可能是反爬虫机制触发，稍后重试

**问题 3: 前端无法访问**
- 确认后端服务已启动（http://localhost:8000）
- 检查 Vite 代理配置（frontend/vite.config.ts）
- 查看浏览器控制台错误信息

### 日志位置

- **后端日志**: 终端输出（uvicorn 日志）
- **前端日志**: 浏览器开发者工具 Console
- **爬取日志**: 实时显示在前端日志面板

## 性能指标

### 爬取速度

- 单章爬取时间: ~1 秒（包含延迟）
- 100 章爬取时间: ~2-3 分钟
- 并发支持: 多任务并发执行

### 存储空间

- 单章平均大小: ~5-10 KB
- 100 章总大小: ~500 KB - 1 MB
- 元数据文件: ~1 KB

## 安全注意事项

1. **合法使用**: 仅用于个人学习和研究，不得用于商业目的
2. **尊重版权**: 爬取的内容应遵守版权法规
3. **适度爬取**: 不要过于频繁地爬取，避免对网站造成负担
4. **数据隐私**: 不要上传或分享爬取的内容

## 未来改进

- [ ] 支持更多小说网站
- [ ] 支持断点续传
- [ ] 支持自定义章节范围
- [ ] 添加章节预览功能
- [ ] 支持导出为 PDF/EPUB 格式
- [ ] 添加搜索历史记录
- [ ] 支持小说内容全文搜索

## 许可证

本项目仅供学习和研究使用。请遵守相关法律法规和网站使用条款。
