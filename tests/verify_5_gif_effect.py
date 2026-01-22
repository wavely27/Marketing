#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证五：漫画动效（GIF替代方案）
在没有FFmpeg的情况下，使用PIL生成GIF动效作为产物验证
"""

import os
from PIL import Image, ImageEnhance

def create_ken_burns_gif(image_path, output_path, duration=3.0, fps=10):
    """
    创建 Ken Burns 效果（推拉）的 GIF
    """
    try:
        if not os.path.exists(image_path):
            print(f"❌ 图片不存在: {image_path}")
            return False
            
        img = Image.open(image_path)
        width, height = img.size
        
        frames = []
        total_frames = int(duration * fps)
        
        print(f"  🎬 处理 {os.path.basename(image_path)} -> GIF ({total_frames}帧)...")
        
        for i in range(total_frames):
            # 计算缩放比例 (1.0 -> 1.2)
            scale = 1.0 + (0.2 * i / total_frames)
            
            # 计算裁剪区域（中心裁剪）
            new_width = width / scale
            new_height = height / scale
            left = (width - new_width) / 2
            top = (height - new_height) / 2
            right = left + new_width
            bottom = top + new_height
            
            # 裁剪并调整大小回原尺寸
            frame = img.crop((left, top, right, bottom))
            frame = frame.resize((width, height), Image.Resampling.LANCZOS)
            
            # 压缩尺寸以减小文件大小
            frame = frame.resize((width // 2, height // 2), Image.Resampling.LANCZOS)
            
            frames.append(frame)
        
        # 保存 GIF
        frames[0].save(
            output_path,
            save_all=True,
            append_images=frames[1:],
            duration=1000/fps,
            loop=0
        )
        return True
        
    except Exception as e:
        print(f"❌ 生成GIF失败: {e}")
        return False

def test_gif_effects():
    print("=" * 60)
    print("验证五：漫画动效（GIF替代方案）")
    print("=" * 60)
    print()
    
    image_dir = "output/images"
    output_dir = "output/video"  # 模拟视频输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 检查源图片
    images = [f for f in os.listdir(image_dir) if f.endswith(".png")]
    if not images:
        print("❌ 未找到源图片，请先运行验证二")
        return False
    
    success_count = 0
    
    for img_name in images[:2]:  # 处理前2张
        input_path = os.path.join(image_dir, img_name)
        output_path = os.path.join(output_dir, f"{os.path.splitext(img_name)[0]}_effect.gif")
        
        print(f"源文件: {input_path}")
        
        if create_ken_burns_gif(input_path, output_path):
            file_size = os.path.getsize(output_path) / 1024
            print(f"  ✅ 生成成功")
            print(f"  💾 已保存: {output_path}")
            print(f"  📦 大小: {file_size:.1f} KB")
            success_count += 1
        
        print()
    
    print("=" * 60)
    if success_count > 0:
        print("🎉 验证通过！已生成动效产物（GIF）")
        return True
    else:
        print("❌ 验证失败")
        return False

if __name__ == "__main__":
    test_gif_effects()
