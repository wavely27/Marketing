# 方案一（调整版）：AI 漫画式短视频生成 - 详细设计

## 核心调整

**原方案问题**：
- ❌ 第4步视觉素材需要人工选择（0%自动化）
- ❌ 依赖素材库建设

**调整方案**：
- ✅ 改为 AI 自动生成图片
- ✅ 采用漫画/静态图片形式
- ✅ 前置流程实现全自动化

---

## 调整后自动化环节（90%自动化率）

| 环节 | 实现方式 | 自动化程度 | 变化 |
|------|---------|-----------|------|
| 1. 内容分析 | GPT-4 API 提取关键情节 | ✅ 100% | 无变化 |
| 2. 爆点提取 | AI情感分析 + 规则引擎 | ✅ 85% | 优化算法 |
| 3. 脚本生成 | Claude/GPT 生成分镜脚本 | ✅ 95% | 增加分镜描述 |
| 4. 视觉素材 | **AI生成漫画图片** | ✅ 90% | ⭐ 核心改进 |
| 5. 配音生成 | Azure TTS / 讯飞语音 | ✅ 100% | 无变化 |
| 6. 视频合成 | FFmpeg 漫画式动画 | ✅ 95% | 优化转场 |
| 7. 字幕特效 | 固定样式自动生成 | ✅ 100% | 无变化 |
| 8. 质量检测 | **人工审核** | ❌ 0% | 保留人工 |

**整体自动化率提升**: 60% → **90%**

---

## 完整工作流程

```
用户上传小说文本
    ↓
【环节1】内容理解与分析
    ├─ AI提取故事梗概
    ├─ 识别人物关系
    ├─ 分析情节节奏
    └─ 输出：结构化数据
    ↓
【环节2】爆点提取与选择
    ├─ 情感曲线分析
    ├─ 冲突点识别（打脸、反转、高潮）
    ├─ 悬念点标记
    └─ 输出：Top 3 爆点片段
    ↓
【环节3】分镜脚本生成
    ├─ 选择爆点（自动/人工）
    ├─ AI生成短视频脚本
    ├─ 划分分镜（3-5个镜头）
    ├─ 每个镜头包含：
    │   ├─ 画面描述（用于AI绘图）
    │   ├─ 旁白文案
    │   ├─ 时长分配
    │   └─ 镜头类型（特写/全景/转场）
    └─ 输出：JSON格式分镜脚本
    ↓
【环节4】⭐ AI生成漫画图片
    ├─ 遍历每个分镜
    ├─ 调用 Stable Diffusion API
    │   ├─ Prompt工程优化
    │   ├─ 风格统一（动漫/国风/现代）
    │   ├─ 角色一致性（LoRA模型）
    │   └─ 分辨率：1080x1920（竖屏）
    ├─ 图片后处理（裁剪、滤镜）
    └─ 输出：3-5张漫画图片
    ↓
【环节5】AI配音生成
    ├─ 提取旁白文本
    ├─ 调用 TTS API
    │   ├─ 音色选择（男/女/少年/御姐）
    │   ├─ 情感控制（激动/平静/悲伤）
    │   └─ 语速调整（1.0-1.3倍速）
    └─ 输出：MP3音频文件
    ↓
【环节6】视频合成（漫画动画）
    ├─ FFmpeg处理
    ├─ 图片动效：
    │   ├─ Ken Burns效果（缓慢推拉）
    │   ├─ 平移扫描
    │   ├─ 景深虚化
    │   └─ 镜头抖动（打斗场景）
    ├─ 转场效果：
    │   ├─ 漫画速度线
    │   ├─ 闪白/闪黑
    │   └─ 分屏切换
    ├─ 配音对齐时间轴
    └─ 添加背景音乐
    ↓
【环节7】字幕与特效
    ├─ 自动生成字幕SRT
    ├─ 字幕样式：
    │   ├─ 描边彩色字体
    │   ├─ 关键词放大高亮
    │   └─ 弹幕式效果
    ├─ 特效元素：
    │   ├─ 漫画符号（爆炸、汗滴）
    │   ├─ 震动线条
    │   └─ CTA引导按钮
    └─ 烧入字幕到视频
    ↓
【环节8】人工质量审核
    ├─ 预览视频
    ├─ 检查项：
    │   ├─ 画面是否匹配剧情
    │   ├─ 配音是否流畅
    │   ├─ 字幕是否正确
    │   └─ 整体观感
    ├─ 不合格 → 重新生成
    └─ 合格 → 导出发布
    ↓
输出成品视频（MP4）
```

---

## 技术栈详细设计

### 1. AI服务选型

#### LLM（脚本生成）
- **首选**: Claude 3.5 Sonnet
  - 理解力强，适合小说文本
  - 成本：$3 / 1M tokens（输入）
- **备选**: GPT-4 Turbo
  - 生成质量高
  - 成本：$10 / 1M tokens

#### AI绘图（图片生成）⭐ 核心
**方案A：云端API（推荐快速启动）**
| 服务 | 优势 | 劣势 | 成本 |
|------|------|------|------|
| **Stability AI** | 官方API，质量稳定 | 需排队，速度中等 | $0.02/图 |
| **Replicate** | 多模型选择，社区活跃 | 价格波动 | $0.015-0.04/图 |
| **飞书妙鸭** | 中文支持好，审核宽松 | 风格偏真人 | ¥0.1/图 |
| **通义万相** | 国内快速，无需翻墙 | 角色一致性弱 | ¥0.05/图 |

**方案B：自部署（成本优化）**
- **Stable Diffusion WebUI** + A1111
- 服务器：AWS/阿里云 GPU实例（T4/V100）
- 成本：¥3-5/小时（按需），月固定¥2000-5000
- 适合：日产100+条后切换

**推荐技术路线**：
```
阶段1：使用 Replicate API（快速验证）
   ↓ 日产量 < 50条
阶段2：切换通义万相（降低成本）
   ↓ 日产量 50-100条
阶段3：自部署 SD WebUI（规模化）
   ↓ 日产量 > 100条
```

#### TTS（配音）
- **首选**: Azure TTS
  - 音色自然度最高
  - 支持SSML（情感标记）
  - 成本：$15 / 1M字符
- **备选**: 讯飞语音
  - 中文效果好
  - 成本：¥50 / 10万次

### 2. 后端架构

```
┌─────────────────────────────────────┐
│         Web前端（Vue 3）             │
│  - 上传小说                          │
│  - 选择爆点                          │
│  - 预览审核                          │
└─────────────┬───────────────────────┘
              │ HTTP API
┌─────────────▼───────────────────────┐
│       API Gateway（Node.js）         │
│  - 用户认证                          │
│  - 任务调度                          │
│  - 进度通知（WebSocket）             │
└─────────────┬───────────────────────┘
              │
    ┌─────────┼─────────┐
    │         │         │
┌───▼───┐ ┌──▼───┐ ┌──▼────┐
│LLM服务│ │AI绘图│ │TTS服务│
│Claude │ │SD API│ │Azure  │
└───┬───┘ └──┬───┘ └──┬────┘
    │        │        │
    └────────┼────────┘
             │
┌────────────▼─────────────────────────┐
│      任务处理引擎（Python）            │
│  ┌──────────────────────────────┐   │
│  │ 1. 内容分析模块              │   │
│  │ 2. 爆点提取模块              │   │
│  │ 3. 脚本生成模块              │   │
│  │ 4. 图片生成调度器 ⭐         │   │
│  │ 5. 配音生成模块              │   │
│  │ 6. 视频合成引擎（FFmpeg）    │   │
│  │ 7. 字幕特效渲染器            │   │
│  └──────────────────────────────┘   │
└──────────────┬───────────────────────┘
               │
┌──────────────▼───────────────────────┐
│       存储层                          │
│  - MinIO（视频/图片/音频）           │
│  - MongoDB（脚本/任务状态）          │
│  - Redis（任务队列/缓存）            │
└──────────────────────────────────────┘
```

### 3. 视频处理（FFmpeg）

#### 漫画式动画效果实现

**效果一：Ken Burns（缓慢推拉镜头）**
```bash
ffmpeg -loop 1 -i scene1.png -t 3 \
  -vf "zoompan=z='min(zoom+0.0015,1.5)':d=75:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920" \
  output.mp4
```

**效果二：平移扫描**
```bash
ffmpeg -loop 1 -i scene2.png -t 3 \
  -vf "zoompan=z='1.3':x='iw/2-(iw/zoom/2)+sin(on/30)*100':s=1080x1920" \
  output.mp4
```

**效果三：转场（漫画速度线）**
```bash
# 使用预制转场素材叠加
ffmpeg -i clip1.mp4 -i clip2.mp4 -i speedlines.mp4 \
  -filter_complex "[0:v][2:v]blend=all_mode=lighten[v1];[v1][1:v]xfade=transition=fade:duration=0.3" \
  transition.mp4
```

#### 完整合成流程
```python
# 伪代码示例
def compose_video(scenes, audio, subtitle):
    clips = []
    
    for i, scene in enumerate(scenes):
        # 根据场景类型选择动效
        if scene.type == "calm":
            effect = ken_burns_slow()
        elif scene.type == "action":
            effect = shake_camera()
        else:
            effect = pan_scan()
        
        # 应用动效
        clip = apply_effect(scene.image, effect, duration=scene.duration)
        clips.append(clip)
    
    # 拼接所有镜头（带转场）
    video = concatenate(clips, transitions=["speedlines", "flash"])
    
    # 添加音频
    video = add_audio(video, audio)
    
    # 烧入字幕
    video = burn_subtitle(video, subtitle, style="comic")
    
    # 添加特效层（漫画符号）
    video = add_comic_effects(video, effects=["explosion", "sweat"])
    
    return video
```

---

## Prompt 工程（AI绘图关键）

### 分镜脚本 Prompt 模板

```
你是一个专业的短视频脚本编剧，擅长小说推文创作。

【任务】
根据提供的小说片段，创作一个15秒短视频脚本，用于在抖音推广这部小说。

【输入】
小说片段：{novel_text}
爆点类型：{hook_type}  # 打脸/反转/高潮

【输出要求】
生成JSON格式的分镜脚本，包含3-4个镜头。每个镜头包括：
1. scene_id: 镜头编号
2. duration: 时长（秒）
3. image_prompt: 画面描述（用于AI绘图，需详细描述场景、人物、动作、氛围）
4. narration: 旁白文案（15字以内）
5. scene_type: 镜头类型（calm平静/action动作/climax高潮）

【风格要求】
- 漫画风格，动漫渲染
- 人物一致性：主角特征保持统一
- 画面有冲击力，吸引眼球
- 第1镜头必须有悬念钩子

【示例输出】
{
  "title": "绝世高手装废物",
  "scenes": [
    {
      "scene_id": 1,
      "duration": 3,
      "image_prompt": "anime style, a young man in tattered clothes被crowd嘲笑, dramatic lighting, detailed face showing calm smile, urban fantasy setting, highly detailed",
      "narration": "所有人都笑他是废物",
      "scene_type": "calm"
    },
    ...
  ]
}
```

### AI绘图 Prompt 优化策略

#### 基础模板
```
{scene_description}, 
{style_keywords},
{quality_boosters},
{negative_prompt}
```

#### 具体示例

**场景1：主角被嘲笑**
```
Positive Prompt:
anime style, 1boy, black short hair, amber eyes, 
wearing torn gray robe, standing in crowded street, 
people pointing and laughing at him, 
calm expression with mysterious smile,
cinematic lighting, dramatic shadows,
fantasy Chinese architecture background,
highly detailed, masterpiece, 8k wallpaper

Negative Prompt:
(worst quality:1.4), (low quality:1.4), 
(normal quality:1.4), lowres, bad anatomy, 
bad hands, multiple views, text, error, 
blurry, jpeg artifacts, watermark
```

**场景2：主角爆发力量**
```
Positive Prompt:
anime style, same 1boy from previous scene,
golden glowing aura surrounding body,
energy waves radiating outward,
shocked crowd in background,
dynamic action pose, power burst effect,
dramatic upward camera angle,
vibrant colors, motion blur,
highly detailed, cinematic lighting

Negative Prompt:
(same as above)
```

#### 保持角色一致性的技巧

**方法1：详细特征描述**
```python
# 提取主角特征，所有分镜重复使用
character_features = """
1boy, black short hair, amber eyes, sharp facial features,
height 180cm, athletic build, fair skin
"""

# 每个场景组合
prompt = f"{character_features}, {scene_description}, {style}"
```

**方法2：使用LoRA模型（进阶）**
```
# 如果自部署SD，可训练角色LoRA
<lora:protagonist_v1:0.8>, {scene_description}
```

**方法3：参考图引导（ControlNet）**
```python
# 使用第一张生成图作为后续参考
params = {
    "prompt": scene_prompt,
    "init_image": first_scene_image,  # 参考图
    "controlnet_model": "canny",      # 边缘保持
    "strength": 0.6                    # 保持程度
}
```

---

## 数据结构设计

### 分镜脚本 JSON Schema

```json
{
  "task_id": "uuid",
  "novel_title": "绝世剑神",
  "novel_excerpt": "原始小说文本...",
  "hook_type": "face_slap",
  "video_config": {
    "duration": 15,
    "aspect_ratio": "9:16",
    "fps": 30,
    "resolution": "1080x1920"
  },
  "scenes": [
    {
      "scene_id": 1,
      "duration": 3.5,
      "image_prompt": {
        "positive": "anime style, 1boy...",
        "negative": "(worst quality:1.4)...",
        "style": "anime",
        "model": "stable-diffusion-xl"
      },
      "image_url": "https://cdn.example.com/scene1.png",
      "narration": {
        "text": "所有人都笑他是废物",
        "voice": "zh-CN-YunxiNeural",
        "speed": 1.1,
        "emotion": "calm"
      },
      "audio_url": "https://cdn.example.com/narration1.mp3",
      "scene_type": "calm",
      "effects": {
        "animation": "ken_burns",
        "transition_out": "speedlines"
      }
    },
    {
      "scene_id": 2,
      "duration": 4.0,
      "image_prompt": {...},
      "narration": {...},
      "scene_type": "action",
      "effects": {
        "animation": "shake",
        "comic_symbols": ["explosion", "impact_lines"],
        "transition_out": "flash_white"
      }
    },
    {
      "scene_id": 3,
      "duration": 4.5,
      "image_prompt": {...},
      "narration": {...},
      "scene_type": "climax",
      "effects": {
        "animation": "zoom_in",
        "text_overlay": "想看后续？点击下方链接！"
      }
    }
  ],
  "background_music": {
    "url": "https://cdn.example.com/bgm_epic.mp3",
    "volume": 0.3,
    "fade_in": 1.0,
    "fade_out": 1.0
  },
  "subtitle_config": {
    "font": "SourceHanSansCN-Bold",
    "size": 48,
    "color": "#FFFFFF",
    "stroke_color": "#000000",
    "stroke_width": 3,
    "position": "bottom",
    "animation": "typewriter"
  },
  "created_at": "2026-01-22T14:56:40Z",
  "status": "completed"
}
```

---

## 成本估算

### 单视频成本（15秒）

| 项目 | 用量 | 单价 | 成本 |
|------|------|------|------|
| LLM（脚本生成） | ~2000 tokens | $3/1M tokens | ¥0.04 |
| AI绘图（4张） | 4 images | ¥0.1/图 | ¥0.40 |
| TTS配音 | ~100字符 | $15/1M字符 | ¥0.01 |
| 服务器计算 | ~30秒 | ¥0.5/分钟 | ¥0.25 |
| **单视频总成本** | - | - | **¥0.70** |

### 规模化成本（月产3000条）

| 成本项 | 月费用 |
|--------|--------|
| 直接成本（3000条 × ¥0.7） | ¥2,100 |
| 服务器（API Gateway + 数据库） | ¥500 |
| 存储（MinIO 100GB） | ¥200 |
| CDN流量（10TB） | ¥800 |
| **月总成本** | **¥3,600** |

**单条视频成本**: ¥1.2（含基础设施）

---

## 开发计划（30天）

### Week 1: 基础搭建
- [Day 1-2] 项目初始化 + 前后端框架
- [Day 3-4] 接入 Claude API（脚本生成）
- [Day 5-7] 接入 AI绘图 API（Replicate）+ Prompt测试

### Week 2: 核心功能
- [Day 8-10] 实现内容分析 + 爆点提取
- [Day 11-12] 实现 TTS 配音生成
- [Day 13-14] FFmpeg视频合成基础（静态拼接）

### Week 3: 效果优化
- [Day 15-17] 实现漫画动效（Ken Burns、平移、转场）
- [Day 18-19] 字幕渲染 + 特效元素
- [Day 20-21] 前端UI（上传、预览、下载）

### Week 4: 测试上线
- [Day 22-24] 完整流程测试 + Bug修复
- [Day 25-26] 性能优化（任务队列、并发处理）
- [Day 27-28] 批量生产测试（10条样本）
- [Day 29-30] 部署上线 + 文档编写

---

## 风险与应对

### 技术风险

| 风险 | 影响 | 应对方案 |
|------|------|----------|
| AI绘图质量不稳定 | 需人工筛选 | 1. 多次生成取最优<br>2. 优化Prompt模板<br>3. 建立质量评分规则 |
| 角色一致性差 | 观感违和 | 1. 详细特征描述<br>2. 使用参考图<br>3. 后期考虑LoRA训练 |
| API限流/超时 | 生产中断 | 1. 多供应商备份<br>2. 请求重试机制<br>3. 本地缓存 |
| FFmpeg渲染慢 | 产能受限 | 1. GPU加速<br>2. 异步任务队列<br>3. 分布式渲染 |

### 业务风险

| 风险 | 影响 | 应对方案 |
|------|------|----------|
| 视频吸引力不足 | 转化率低 | 1. AB测试不同风格<br>2. 数据驱动优化<br>3. 人工介入调整 |
| 平台审核不通过 | 无法发布 | 1. 敏感词过滤<br>2. 内容合规检测<br>3. 多版本生成 |
| 同质化严重 | 竞争力弱 | 1. 多风格模板<br>2. 引入随机性<br>3. 定期更新素材 |

---

## 后续优化方向

### 短期（1-3个月）
1. **角色一致性提升**
   - 训练专用LoRA模型
   - 建立角色素材库
   
2. **效果库扩展**
   - 增加10+种动画效果
   - 丰富转场样式
   
3. **智能化提升**
   - 自动选择最佳爆点
   - AI质量评分（减少人工审核）

### 中期（3-6个月）
1. **从静态到动态**
   - 引入AI视频生成（Pika/Runway）
   - 实现简单角色动作
   
2. **风格多样化**
   - 支持多种画风（国风/赛博朋克/写实）
   - 用户自定义风格
   
3. **数据闭环**
   - 收集播放数据
   - 反馈优化模型

### 长期（6-12个月）
1. **完全自动化**
   - AI质量检测替代人工
   - 自动发布到平台
   
2. **智能投放**
   - 根据历史数据预测爆款
   - 自动调整生产策略

---

## 关键指标（KPI）

### 生产效率
- 单视频生成时间：< 5分钟
- 人工审核时间：< 1分钟/条
- 日产量：30-50条（单实例）

### 质量指标
- 人工审核通过率：> 80%
- 平台审核通过率：> 95%
- 图片质量评分：> 7.5/10

### 成本指标
- 单视频成本：< ¥1.5
- 月运营成本：< ¥5000（1000条产能）

### 效果指标（发布后）
- 平均播放量：> 5000
- 完播率：> 40%
- 点击率：> 3%

---

**更新时间**: 2026-01-22
**状态**: 方案确定，待开发
**下一步**: 确认技术选型 → 搭建项目脚手架
