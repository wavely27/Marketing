import json
import re
from typing import Tuple
from openai import OpenAI
from app.core.config import settings
from app.models.cost import LLMUsage

class LLMService:
    def __init__(self):
        self.client = OpenAI(
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=settings.DASHSCOPE_API_KEY
        )
        self.model = "qwen-turbo"

    def _extract_json(self, text: str) -> dict:
        """
        从文本中健壮地提取 JSON
        """
        text = text.strip()
        
        # 0. 简单清理 markdown 标记
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            # 1. 尝试直接解析
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        try:
            # 2. 尝试提取最外层的 {} (非贪婪匹配可能更好，但贪婪匹配通常适用)
            # 使用 find 查找第一个 { 和最后一个 }
            start = text.find('{')
            end = text.rfind('}')
            
            if start != -1 and end != -1:
                json_str = text[start : end+1]
                return json.loads(json_str)
                
        except Exception as e:
            print(f"JSON Extraction Error: {e}")
            
        raise ValueError(f"Could not extract valid JSON. Content: {text[:100]}...")

    def generate_script(self, novel_text: str) -> Tuple[dict, LLMUsage]:
        prompt = f"""你是顶级短视频脚本编剧，擅长小说推文创作。你的脚本以画面感强、情节紧凑、情感充沛著称。

【任务】
根据提供的小说片段，创作一个引人入胜的短视频脚本，用于在抖音推广这部小说。

【输入小说片段】
{novel_text}

【脚本要求】
1. **分镜数量**：8-10 个分镜
2. **每个分镜时长**：10 秒
3. **画外音要求**（重要！）：
   - 每段画外音 **至少 100 字**（不得少于 100 字！）
   - 采用第三人称全知视角叙述
   - 描写要生动详细，包含：
     * 人物动作、表情、心理活动
     * 环境氛围、场景细节
     * 冲突张力、情感波动
   - 语言要有画面感和代入感
   - 使用短句和节奏感强的表达
   - 避免空洞的总结，要有具体细节

4. **分镜结构**：
   - 开头（2个分镜）：设置悬念，引出冲突
   - 中间（5-6个分镜）：展开故事，情感升华，矛盾激化
   - 结尾（2个分镜）：高潮反转，留白引发好奇

5. **图片生成提示词**：
   - 使用英文
   - 详细描述画面：人物外观、动作、表情、场景、光影、构图
   - 风格：anime style, cinematic, dramatic lighting
   - 包含情绪氛围词汇

【输出格式】
严格按以下 JSON 格式返回，不要包含任何其他文字、Markdown 标记：

{{
  "scenes": [
    {{
      "scene_id": 1,
      "duration": 10.0,
      "image_prompt": {{
        "positive": "anime style, detailed description in English...",
        "negative": "low quality, blurry, text, watermark"
      }},
      "narration": {{
        "text": "画外音文案（至少100字，生动详细，有画面感）",
        "emotion": "calm/excited/tense/melancholy"
      }}
    }}
  ]
}}

【脚本示例参考】
好的画外音应该像这样（注意细节和画面感）：
"夕阳西下，废墟中的断壁残垣拉出长长的阴影。少年林枫站在演武场中央，破旧的长袍在风中猎猎作响。他的眼神坚毅如铁，尽管周围响起的是刺耳的嘲笑声。'废物！'、'垃圾！'这些词汇如利刃般刺向他，但他的拳头却握得更紧了。十年前，他还是天才，如今却沦为笑柄。但他知道，命运的齿轮即将转动，那枚古老的吊坠正在胸口发烫，仿佛在呼应着他不屈的意志。今天，他要用行动证明——真正的强者，从不惧怕重新站起来！"

现在开始创作，只返回 JSON 字符串。
"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from LLM")
            
            input_tokens = response.usage.prompt_tokens if response.usage else 0
            output_tokens = response.usage.completion_tokens if response.usage else 0
            
            usage = LLMUsage(
                model=self.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )
                
            return self._extract_json(content), usage
            
        except Exception as e:
            print(f"LLM Error: {e}")
            raise

llm_service = LLMService()
