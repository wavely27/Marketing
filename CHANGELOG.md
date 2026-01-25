# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.4.0] - 2026-01-26

### 新增
- **番茄小说字体反爬破解**: 实现 `FanqieDecoder` 类，解码 Unicode 私有区加密字符
- **视频字幕功能**: `create_scene_video` 自动为视频添加底部字幕，支持中文自动换行
- **字幕样式配置**: 白色文字 + 黑色描边，底部居中显示，字体大小自适应

### 优化
- **爬虫解码器集成**: `crawl_chapters()` 自动解码标题和内容
- **字幕换行算法**: 在标点符号处优先换行，每行最多25字符
- **字体回退机制**: 优先使用 SimHei 字体，不可用时自动回退

### 技术细节
- 加密字符范围: 0xE3E8-0xE55B (372个字符映射)
- 字幕位置: 视频底部 8% 处
- 字幕宽度: 视频宽度的 85%

## [0.3.0] - 2026-01-25

### 新增
- **API 消耗追踪**：实时显示 LLM tokens、图片生成次数、音频合成字符数
- **任务历史记录**：LocalStorage 持久化，支持查看和回放历史任务（最多 50 条）
- **累计消耗统计**：顶部看板展示所有任务的总 API 消耗
- **CORS 可配置**：通过环境变量 `CORS_ORIGINS` 控制允许的跨域源

### 优化
- **视频内容增强**：8-10 个分镜（原 3-5 个），每个 10 秒（原 3 秒），脚本更具吸引力
- **后端内存管理**：OrderedDict + 线程锁，自动清理超过 1000 个的旧任务，防止内存泄漏
- **前端轮询保护**：最大 300 次（10 分钟）超时限制，防止无限轮询
- **历史截断优化**：删除旧任务时自动重新计算累计统计，保证数据一致性
- **LLM Prompt**：temperature 从 0.7 降至 0.5，提高输出稳定性

### 修复
- **视频替换 BUG**：添加时间戳参数 `?t=` 和 `:key` 属性，确保连续生成视频时页面正确刷新
- **LocalStorage 健壮性**：JSON 解析错误处理，数据损坏时自动重置为默认值
- **并发安全**：为共享 tasks 字典的所有访问添加线程锁保护
- **清理调试代码**：移除生产环境不必要的 DEBUG print 语句

### 安全性
- **环境变量**：DASHSCOPE_API_KEY 通过 .env 加载，不暴露在代码中
- **CORS 配置**：支持生产环境指定具体域名，避免 `allow_origins=["*"]` 的安全风险

## [0.2.0] - 2026-01-22

### 新增
- 基础视频生成工作流
- LLM 脚本生成
- 图片生成（万象 wanx-v1）
- 语音合成（Sambert TTS）
- 视频合成与拼接

### 功能
- 前端 Vue3 + Tailwind CSS 界面
- 后端 FastAPI + Python
- 实时任务状态轮询
- 生成日志展示

## [0.1.0] - 初始版本
- 项目结构搭建
