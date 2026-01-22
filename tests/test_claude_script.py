#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证一：Claude API 脚本生成测试
"""

import anthropic
import json
import os
from datetime import datetime

# 测试用小说片段
TEST_NOVEL = """
"废物！"
"就你也配进入天剑宗？"
围观的弟子们肆无忌惮地嘲笑着。
林枫低着头，沉默不语。三年前那场大战，他的丹田被毁，修为尽失。曾经的天才，如今成了人人唾弃的废物。
"师兄，这种废物就该赶出宗门！"
就在此时，林枫缓缓抬起头，嘴角勾起一抹诡异的笑容。
"废物？三年之期已到，今日起，我要你们跪着向我忏悔！"
轰——！
一股恐怖的威压从他身上爆发，金色的光芒冲天而起！
众人惊呆了，这……这是传说中的王者境界！
"""

PROMPT_TEMPLATE = """你是专业的短视频脚本编剧，擅长小说推文创作。

【任务】
根据提供的小说片段，创作一个15秒短视频脚本，用于在抖音推广这部小说。

【输入】
小说片段：
{novel_text}

【输出要求】
生成JSON格式的分镜脚本，包含3-4个镜头。每个镜头包括：
1. scene_id: 镜头编号（整数）
2. duration: 时长（浮点数，秒）
3. image_prompt: 画面描述对象
   - positive: 正面提示词（英文，详细场景描述，>50字）
   - negative: 负面提示词（英文）
   - style: "anime"
4. narration: 旁白对象
   - text: 旁白文案（中文，15字以内）
   - emotion: 情感（calm/excited/angry/sad）
5. scene_type: 镜头类型（calm/action/climax）

【风格要求】
- 漫画/动漫风格
- 人物一致性：主角特征保持统一（如：黑色短发、琥珀色眼睛等）
- 画面有冲击力，吸引眼球
- 第1镜头必须有悬念钩子
- positive prompt要详细描述场景、人物、动作、氛围、光影

【示例输出格式】
{{
  "title": "三年之期已到",
  "hook_type": "face_slap",
  "total_duration": 15,
  "scenes": [
    {{
      "scene_id": 1,
      "duration": 3.5,
      "image_prompt": {{
        "positive": "anime style, 1boy, black short hair, amber eyes, wearing torn gray robe, standing in sect plaza surrounded by laughing crowd, people pointing at him, calm expression with mysterious smile, Chinese fantasy architecture background, dramatic lighting, highly detailed, masterpiece",
        "negative": "(worst quality:1.4), (low quality:1.4), lowres, bad anatomy, bad hands, text, error, blurry, watermark",
        "style": "anime"
      }},
      "narration": {{
        "text": "所有人都笑他是废物",
        "emotion": "calm"
      }},
      "scene_type": "calm"
    }}
  ]
}}

直接输出JSON，不要其他文字说明。确保JSON格式正确，可被Python json.loads()解析。
"""


def test_claude_script_generation():
    """测试Claude API生成分镜脚本"""
    
    print("=" * 60)
    print("验证一：Claude API 脚本生成测试")
    print("=" * 60)
    print()
    
    # 检查API Key
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ 错误：未设置 ANTHROPIC_API_KEY 环境变量")
        print("请设置：export ANTHROPIC_API_KEY='your-api-key'")
        return False
    
    try:
        # 初始化客户端
        print("📡 初始化 Claude 客户端...")
        client = anthropic.Anthropic(api_key=api_key)
        
        # 生成脚本
        print("🎬 开始生成分镜脚本...")
        print(f"输入小说片段：{len(TEST_NOVEL)} 字符")
        print()
        
        start_time = datetime.now()
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=3000,
            temperature=0.7,
            messages=[{
                "role": "user",
                "content": PROMPT_TEMPLATE.format(novel_text=TEST_NOVEL)
            }]
        )
        
        end_time = datetime.now()
        elapsed = (end_time - start_time).total_seconds()
        
        print(f"✅ API 调用成功！耗时: {elapsed:.2f} 秒")
        print()
        
        # 提取响应内容
        content = response.content[0].text
        
        # 尝试解析JSON
        print("🔍 解析 JSON 响应...")
        try:
            # 清理可能的markdown代码块标记
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            script = json.loads(content)
            print("✅ JSON 解析成功")
            print()
            
        except json.JSONDecodeError as e:
            print(f"❌ JSON 解析失败: {e}")
            print("原始响应:")
            print(content)
            return False
        
        # 验证脚本结构
        print("🔍 验证脚本结构...")
        checks = []
        
        # 检查必需字段
        checks.append(("包含 title 字段", "title" in script))
        checks.append(("包含 scenes 数组", "scenes" in script and isinstance(script["scenes"], list)))
        
        if "scenes" in script:
            scene_count = len(script["scenes"])
            checks.append((f"分镜数量 3-4 个", 3 <= scene_count <= 4))
            
            # 检查总时长
            total_duration = sum(s.get("duration", 0) for s in script["scenes"])
            checks.append((f"总时长 12-18 秒", 12 <= total_duration <= 18))
            
            # 检查每个分镜
            for i, scene in enumerate(script["scenes"], 1):
                checks.append((f"场景{i}: 有 scene_id", "scene_id" in scene))
                checks.append((f"场景{i}: 有 duration", "duration" in scene))
                checks.append((f"场景{i}: 有 image_prompt", "image_prompt" in scene))
                checks.append((f"场景{i}: 有 narration", "narration" in scene))
                checks.append((f"场景{i}: 有 scene_type", "scene_type" in scene))
                
                if "image_prompt" in scene:
                    ip = scene["image_prompt"]
                    checks.append((f"场景{i}: positive prompt 存在", "positive" in ip))
                    if "positive" in ip:
                        prompt_len = len(ip["positive"])
                        checks.append((f"场景{i}: positive prompt 足够详细 (>{50}字)", prompt_len > 50))
                    checks.append((f"场景{i}: negative prompt 存在", "negative" in ip))
                    checks.append((f"场景{i}: style='anime'", ip.get("style") == "anime"))
                
                if "narration" in scene:
                    nar = scene["narration"]
                    checks.append((f"场景{i}: 旁白文案存在", "text" in nar))
                    if "text" in nar:
                        text_len = len(nar["text"])
                        checks.append((f"场景{i}: 旁白简洁 (<20字)", text_len <= 20))
                    checks.append((f"场景{i}: 情感标记存在", "emotion" in nar))
        
        # 打印检查结果
        passed = 0
        failed = 0
        for check_name, result in checks:
            status = "✅" if result else "❌"
            print(f"{status} {check_name}")
            if result:
                passed += 1
            else:
                failed += 1
        
        print()
        print(f"通过: {passed}/{len(checks)} 项")
        print()
        
        # 保存结果
        output_file = "output/claude_script_test.json"
        os.makedirs("output", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False, indent=2)
        print(f"💾 脚本已保存到: {output_file}")
        print()
        
        # 打印生成的脚本概览
        print("📋 生成的脚本概览:")
        print(f"标题: {script.get('title', 'N/A')}")
        print(f"总时长: {total_duration:.1f} 秒")
        print(f"分镜数: {scene_count} 个")
        print()
        
        for i, scene in enumerate(script["scenes"], 1):
            print(f"场景 {i}:")
            print(f"  时长: {scene.get('duration', 0)} 秒")
            print(f"  类型: {scene.get('scene_type', 'N/A')}")
            print(f"  旁白: {scene.get('narration', {}).get('text', 'N/A')}")
            print(f"  情感: {scene.get('narration', {}).get('emotion', 'N/A')}")
            print()
        
        # 统计信息
        print("📊 统计信息:")
        print(f"API 耗时: {elapsed:.2f} 秒")
        print(f"输入 tokens: {response.usage.input_tokens}")
        print(f"输出 tokens: {response.usage.output_tokens}")
        print()
        
        # 判断是否通过
        success_rate = passed / len(checks)
        if success_rate >= 0.9:
            print("🎉 验证通过！Claude API 脚本生成能力达标")
            return True
        elif success_rate >= 0.7:
            print("⚠️  部分通过，有些项目需要优化")
            return True
        else:
            print("❌ 验证未通过，需要调整 Prompt")
            return False
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_claude_script_generation()
    exit(0 if success else 1)
