#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证四：TTS 配音服务（使用阿里百炼 Sambert）
"""

import os
import time
from dashscope.audio.tts import SpeechSynthesizer
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

def test_sambert_tts():
    print("=" * 60)
    print("验证四：阿里百炼 Sambert TTS 测试")
    print("=" * 60)
    print()
    
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("❌ 错误：未读取到 DASHSCOPE_API_KEY")
        return False
        
    # 测试文本
    TEST_CASES = [
        {
            "text": "所有人都笑他是废物，林枫低着头，沉默不语。",
            "voice": "sambert-zhichu-v1",  # 知初（温柔女声）
            "filename": "output/audio/sambert_scene_1.mp3"
        },
        {
            "text": "三年之期已到！今日起，我要你们跪着向我忏悔！",
            "voice": "sambert-zhihao-v1",    # 知豪（激昂男声）
            "filename": "output/audio/sambert_scene_2.mp3"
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
            # 使用 Sambert 模型
            result = SpeechSynthesizer.call(
                model=case['voice'],
                text=case['text'],
                sample_rate=48000,
                format='mp3'
            )
            
            elapsed = time.time() - start_time
            
            if result.get_audio_data() is not None:
                # 写入文件
                with open(case['filename'], 'wb') as f:
                    f.write(result.get_audio_data())
                
                file_size = os.path.getsize(case['filename']) / 1024
                print(f"  ✅ 生成成功")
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
        print("🎉 验证通过！阿里百炼 Sambert TTS 可用")
        return True
    else:
        print("❌ 验证失败：部分音频未生成")
        return False

if __name__ == "__main__":
    test_sambert_tts()
