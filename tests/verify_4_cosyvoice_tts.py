#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证四：TTS 配音服务（使用阿里百炼 CosyVoice）
"""

import os
import sys
import time
from dashscope.audio.tts import SpeechSynthesizer

def test_cosyvoice_tts():
    print("=" * 60)
    print("验证四：阿里百炼 CosyVoice TTS 测试")
    print("=" * 60)
    print()
    
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("❌ 错误：未设置 DASHSCOPE_API_KEY 环境变量")
        print("请执行：export DASHSCOPE_API_KEY='your-api-key'")
        return False
        
    # 测试文本
    TEST_CASES = [
        {
            "text": "所有人都笑他是废物，林枫低着头，沉默不语。",
            "voice": "longxiaochun",  # 龙小淳（温柔女声）
            "filename": "output/audio/scene_1_narration.mp3"
        },
        {
            "text": "三年之期已到！今日起，我要你们跪着向我忏悔！",
            "voice": "longlaotie",    # 龙老铁（激昂男声）
            "filename": "output/audio/scene_2_shout.mp3"
        }
    ]
    
    os.makedirs("output/audio", exist_ok=True)
    
    success_count = 0
    
    for i, case in enumerate(TEST_CASES, 1):
        print(f"━━━ 测试 {i}: {case['filename']} ━━━")
        print(f"文本: {case['text']}")
        print(f"音色: {case['voice']}")
        
        start_time = time.time()
        
        try:
            # 初始化合成器
            # 注意：dashscope SDK 1.25.0 使用 call 类方法或实例方法
            # 这里直接使用 SpeechSynthesizer.call
            
            result = SpeechSynthesizer.call(
                model='cosyvoice-v1',
                text=case['text'],
                voice=case['voice'],
                format='mp3'
            )
            
            elapsed = time.time() - start_time
            
            if result.get_audio_data() is not None:
                # result 是 SpeechSynthesisResult 对象
                # 包含 request_id, usage 等信息
                print(f"  ✅ 请求成功")
                
                # 保存文件
                with open(case['filename'], 'wb') as f:
                    f.write(result.get_audio_data())
                
                file_size = os.path.getsize(case['filename']) / 1024
                print(f"  💾 已保存: {case['filename']}")
                print(f"  📦 大小: {file_size:.1f} KB")
                print(f"  ⏱️  耗时: {elapsed:.2f} 秒")
                success_count += 1
            else:
                print(f"  ❌ 生成失败: {getattr(result, 'message', 'Unknown error')}")
                
        except Exception as e:
            print(f"  ❌ 异常: {e}")
        
        print()
    
    print("=" * 60)
    if success_count == len(TEST_CASES):
        print("🎉 验证通过！阿里百炼 CosyVoice 可用")
        return True
    else:
        print("❌ 验证失败：部分音频未生成")
        return False

if __name__ == "__main__":
    test_cosyvoice_tts()
