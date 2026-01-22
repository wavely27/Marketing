#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import json
import time
import base64
from datetime import datetime

try:
    import dashscope
    from dashscope import ImageSynthesis
except ImportError:
    print("❌ 缺少依赖，正在安装...")
    os.system("pip3 install dashscope")
    import dashscope
    from dashscope import ImageSynthesis

TEST_PROMPTS = [
    {
        "id": 1,
        "name": "主角被嘲笑",
        "positive": "anime style, 1boy, age 20, black short hair, amber eyes, wearing torn gray robe, standing in sect plaza, surrounded by laughing crowd pointing at him, calm mysterious smile, dramatic lighting, Chinese fantasy architecture background, highly detailed, masterpiece",
        "negative": "worst quality, low quality, bad anatomy, bad hands, text, watermark, blurry"
    },
    {
        "id": 2,
        "name": "主角爆发力量",
        "positive": "anime style, same 1boy, black short hair, amber eyes, torn gray robe, golden aura bursting from body, energy waves radiating, shocked crowd background, dynamic pose, motion blur, epic lighting, highly detailed",
        "negative": "worst quality, low quality, bad anatomy, text, watermark"
    }
]


def test_wanx_image_generation():
    print("=" * 60)
    print("验证二：通义万相 AI 绘图测试")
    print("=" * 60)
    print()
    
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("❌ 错误：未设置 DASHSCOPE_API_KEY 环境变量")
        print()
        print("请执行：")
        print("export DASHSCOPE_API_KEY='sk-4606fd2047704648a31adadfdbe85186'")
        return False
    
    dashscope.api_key = api_key
    
    print("📝 测试说明：")
    print("  - 使用通义万相（阿里巴巴）")
    print("  - 生成 2 张测试图片")
    print("  - 验证图片生成速度和质量")
    print()
    
    os.makedirs("output/images", exist_ok=True)
    
    results = []
    
    for prompt_data in TEST_PROMPTS:
        print(f"━━━ 场景 {prompt_data['id']}: {prompt_data['name']} ━━━")
        print(f"Prompt: {prompt_data['positive'][:80]}...")
        print()
        
        start_time = time.time()
        
        try:
            print("  📡 调用通义万相 API...")
            
            rsp = ImageSynthesis.call(
                model='wanx-v1',
                prompt=prompt_data['positive'],
                negative_prompt=prompt_data['negative'],
                n=1,
                size='1024*1024',
                style='<anime>'
            )
            
            elapsed = time.time() - start_time
            
            if rsp.status_code == 200:
                print(f"  ✅ 生成成功！耗时: {elapsed:.1f} 秒")
                
                if hasattr(rsp.output, 'results') and len(rsp.output.results) > 0:
                    image_url = rsp.output.results[0].url
                    print(f"  📷 图片URL: {image_url}")
                    
                    try:
                        import urllib.request
                        image_path = f"output/images/scene_{prompt_data['id']}.png"
                        urllib.request.urlretrieve(image_url, image_path)
                        print(f"  💾 已保存到: {image_path}")
                        
                        file_size = os.path.getsize(image_path) / 1024
                        print(f"  📦 文件大小: {file_size:.1f} KB")
                        
                        results.append({
                            "scene": prompt_data['name'],
                            "success": True,
                            "time": elapsed,
                            "url": image_url,
                            "path": image_path,
                            "size_kb": file_size
                        })
                    except Exception as e:
                        print(f"  ⚠️  下载图片失败: {e}")
                        results.append({
                            "scene": prompt_data['name'],
                            "success": True,
                            "time": elapsed,
                            "url": image_url,
                            "error": str(e)
                        })
                else:
                    print(f"  ❌ 响应中没有图片")
                    results.append({
                        "scene": prompt_data['name'],
                        "success": False,
                        "time": elapsed,
                        "error": "No image in response"
                    })
            else:
                print(f"  ❌ 生成失败: {rsp.code} - {rsp.message}")
                results.append({
                    "scene": prompt_data['name'],
                    "success": False,
                    "time": elapsed,
                    "error": f"{rsp.code}: {rsp.message}"
                })
            
            print()
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"  ❌ 异常: {e}")
            print()
            results.append({
                "scene": prompt_data['name'],
                "success": False,
                "time": elapsed,
                "error": str(e)
            })
    
    print("=" * 60)
    print("📊 测试结果汇总")
    print("=" * 60)
    print()
    
    success_count = sum(1 for r in results if r.get("success"))
    total_count = len(results)
    
    print(f"成功率: {success_count}/{total_count} ({success_count/total_count*100:.0f}%)")
    print()
    
    if success_count > 0:
        avg_time = sum(r["time"] for r in results if r.get("success")) / success_count
        print(f"平均生成时间: {avg_time:.1f} 秒")
        
        saved_images = [r for r in results if r.get("success") and "path" in r]
        if saved_images:
            avg_size = sum(r["size_kb"] for r in saved_images) / len(saved_images)
            print(f"平均文件大小: {avg_size:.1f} KB")
        print()
    
    print("详细结果:")
    for i, result in enumerate(results, 1):
        status = "✅" if result.get("success") else "❌"
        print(f"{status} 场景 {i}: {result['scene']}")
        print(f"   耗时: {result['time']:.1f} 秒")
        if result.get("success"):
            if "path" in result:
                print(f"   文件: {result['path']}")
        else:
            print(f"   错误: {result.get('error', 'Unknown')}")
    
    print()
    print("=" * 60)
    print("📋 评估检查")
    print("=" * 60)
    print()
    
    checks = [
        ("API 可正常访问", success_count > 0),
        ("成功率达标 (>80%)", success_count / total_count >= 0.8),
        ("生成速度合理 (<15秒)", all(r["time"] < 15 for r in results)),
        ("图片成功保存", any("path" in r for r in results if r.get("success"))),
    ]
    
    passed = 0
    for check_name, result in checks:
        status = "✅" if result else "❌"
        print(f"{status} {check_name}")
        if result:
            passed += 1
    
    print()
    print(f"通过: {passed}/{len(checks)} 项")
    print()
    
    if passed >= 3:
        print("🎉 验证通过！通义万相 AI 绘图服务可用")
        print()
        print("📌 优势:")
        print("   • 国内直连，速度快")
        print("   • 有免费额度")
        print("   • 支持动漫风格")
        print("   • 单张成本约 ¥0.05")
        print()
        print("💡 提示：")
        print("   查看生成的图片: open output/images/")
        return True
    else:
        print("⚠️  部分检查未通过")
        return False


if __name__ == "__main__":
    print()
    print("=" * 60)
    print("提示：请确保已设置环境变量")
    print("export DASHSCOPE_API_KEY='sk-4606fd2047704648a31adadfdbe85186'")
    print("=" * 60)
    print()
    
    success = test_wanx_image_generation()
    
    print()
    print("=" * 60)
    if success:
        print("✅ 验证二：通义万相 AI 绘图 - 通过")
        print()
        print("✅ 准备好验证第三项了吗？告诉我继续！")
    else:
        print("❌ 验证二：通义万相 AI 绘图 - 未通过")
        print()
        print("请检查：")
        print("1. API Key 是否正确")
        print("2. 网络是否正常")
        print("3. 是否有免费额度")
    print("=" * 60)
    
    sys.exit(0 if success else 1)
