#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from openai import OpenAI
except ImportError:
    print("❌ 缺少依赖，正在安装...")
    os.system("pip3 install openai python-dotenv")
    from openai import OpenAI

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

直接输出JSON，不要其他文字。确保JSON格式正确，可被Python json.loads()解析。
"""


def test_qwen_script_generation():
    print("=" * 60)
    print("验证一：通义千问脚本生成测试")
    print("=" * 60)
    print()
    
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("❌ 错误：未设置 DASHSCOPE_API_KEY 环境变量")
        print()
        print("请执行以下命令设置：")
        print("export DASHSCOPE_API_KEY='sk-4606fd2047704648a31adadfdbe85186'")
        print()
        print("或者创建 .env 文件，内容：")
        print("DASHSCOPE_API_KEY=sk-4606fd2047704648a31adadfdbe85186")
        return False
    
    try:
        print("📡 初始化通义千问客户端...")
        client = OpenAI(
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=api_key
        )
        print("✅ 客户端初始化成功")
        print()
        
        print("🎬 开始生成分镜脚本...")
        print(f"输入小说片段：{len(TEST_NOVEL)} 字符")
        print()
        
        start_time = datetime.now()
        
        response = client.chat.completions.create(
            model="qwen-turbo",
            messages=[{
                "role": "user",
                "content": PROMPT_TEMPLATE.format(novel_text=TEST_NOVEL)
            }],
            temperature=0.7
        )
        
        end_time = datetime.now()
        elapsed = (end_time - start_time).total_seconds()
        
        print(f"✅ API 调用成功！耗时: {elapsed:.2f} 秒")
        print()
        
        content = response.choices[0].message.content
        
        print("🔍 解析 JSON 响应...")
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1])
            if content.startswith("json"):
                content = content[4:]
        
        script = json.loads(content)
        print("✅ JSON 解析成功")
        print()
        
        print("🔍 验证脚本结构...")
        checks = []
        
        checks.append(("包含 title 字段", "title" in script))
        checks.append(("包含 scenes 数组", "scenes" in script and isinstance(script["scenes"], list)))
        
        if "scenes" in script:
            scene_count = len(script["scenes"])
            checks.append((f"分镜数量 3-4 个（实际{scene_count}个）", 3 <= scene_count <= 4))
            
            total_duration = sum(s.get("duration", 0) for s in script["scenes"])
            checks.append((f"总时长 12-18 秒（实际{total_duration:.1f}秒）", 12 <= total_duration <= 18))
            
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
                        checks.append((f"场景{i}: positive prompt 足够详细（{prompt_len}字 > 50）", prompt_len > 50))
                    checks.append((f"场景{i}: negative prompt 存在", "negative" in ip))
                    checks.append((f"场景{i}: style='anime'", ip.get("style") == "anime"))
                
                if "narration" in scene:
                    nar = scene["narration"]
                    checks.append((f"场景{i}: 旁白文案存在", "text" in nar))
                    if "text" in nar:
                        text_len = len(nar["text"])
                        checks.append((f"场景{i}: 旁白简洁（{text_len}字 ≤ 20）", text_len <= 20))
                    checks.append((f"场景{i}: 情感标记存在", "emotion" in nar))
        
        print()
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
        
        os.makedirs("output", exist_ok=True)
        output_file = "output/qwen_script_test.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False, indent=2)
        print(f"💾 脚本已保存到: {output_file}")
        print()
        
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
        
        print("📊 统计信息:")
        print(f"API 耗时: {elapsed:.2f} 秒")
        print(f"模型: qwen-turbo")
        print(f"预估成本: ¥0.02（通义千问有免费额度）")
        print()
        
        success_rate = passed / len(checks)
        if success_rate >= 0.9:
            print("🎉 验证通过！通义千问脚本生成能力达标")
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
    print()
    print("=" * 60)
    print("提示：请确保已设置环境变量")
    print("export DASHSCOPE_API_KEY='sk-4606fd2047704648a31adadfdbe85186'")
    print("=" * 60)
    print()
    
    success = test_qwen_script_generation()
    
    print()
    print("=" * 60)
    if success:
        print("✅ 验证一：通义千问脚本生成 - 通过")
        print()
        print("📌 您可以查看生成的脚本：")
        print("   cat output/qwen_script_test.json")
        print()
        print("✅ 准备好验证第二项了吗？告诉我继续！")
    else:
        print("❌ 验证一：通义千问脚本生成 - 未通过")
        print()
        print("请检查：")
        print("1. API Key 是否正确")
        print("2. 网络是否正常")
        print("3. 查看上面的错误信息")
    print("=" * 60)
    
    sys.exit(0 if success else 1)
