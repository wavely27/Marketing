import json
import re
from openai import OpenAI
from app.core.config import settings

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
        print(f"DEBUG: Raw LLM Response: {text}") # 调试输出
        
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

    def generate_script(self, novel_text: str) -> dict:
        prompt = f"""你是专业的短视频脚本编剧，擅长小说推文创作。

【任务】
根据提供的小说片段，创作一个15秒短视频脚本，用于在抖音推广这部小说。

【输入】
小说片段：
{novel_text}

【输出要求】
必须严格遵守以下 JSON 格式返回，不要包含任何其他文字、Markdown 标记或代码块：

{{
  "scenes": [
    {{
      "scene_id": 1,
      "duration": 3.0,
      "image_prompt": {{
        "positive": "anime style, 1boy, detailed description...",
        "negative": "low quality, text"
      }},
      "narration": {{
        "text": "旁白文案",
        "emotion": "calm"
      }}
    }}
  ]
}}

【风格要求】
- 漫画/动漫风格
- 人物一致性：主角特征保持统一
- 画面有冲击力，吸引眼球
- 第1镜头必须有悬念钩子
- 总时长控制在15秒左右

只返回 JSON 字符串。
"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from LLM")
                
            return self._extract_json(content)
            
        except Exception as e:
            print(f"LLM Error: {e}")
            raise

llm_service = LLMService()
