import sys
import os
import asyncio
from datetime import datetime

# 添加 backend 路径到 sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), "../backend"))

from app.services.llm_service import llm_service
from app.services.image_service import image_service
from app.services.audio_service import audio_service
from app.services.video_service import video_service

async def run_integration_test():
    print("=" * 60)
    print("开始集成测试 (MVP 工作流)")
    print("=" * 60)
    
    novel_text = "林枫冷笑一声，手中的长剑猛然挥出！金色的剑气瞬间贯穿了敌人的胸膛。他缓缓收剑，转身离去，只留下一个孤傲的背影。"
    task_id = "test_task_" + datetime.now().strftime("%Y%m%d%H%M%S")
    
    try:
        # 1. 生成脚本
        print("\n[1/4] 生成分镜脚本...")
        # 为了快速验证，手动限制为 1 个场景
        script = {
            "scenes": [
                {
                    "scene_id": 1,
                    "duration": 3.0,
                    "image_prompt": {"positive": "anime style, 1boy, holding sword, sneering, dynamic pose, golden sword energy, detailed background", "negative": "low quality"},
                    "narration": {"text": "林枫冷笑一声，手中的长剑猛然挥出！", "emotion": "excited"}
                }
            ]
        }
        
        # 原逻辑注释掉
        # if not os.getenv("DASHSCOPE_API_KEY"):
        #     ...
        # else:
        #     script = llm_service.generate_script(novel_text)
            
        print(f"✅ 脚本准备完成: {len(script['scenes'])} 个场景 (测试模式)")
        
        scene_videos = []
        
        # 2. 生成素材 & 3. 合成视频
        for i, scene in enumerate(script['scenes']):
            print(f"\n--- 处理场景 {i+1} ---")
            
            # 图片
            print("  Generating Image...")
            if not os.getenv("DASHSCOPE_API_KEY"):
                # Mock 图片生成 (复制之前的测试图)
                img_path = f"output/images/scene_{i+1}.png"
                if not os.path.exists(img_path):
                    # 创建个假文件
                    os.makedirs(os.path.dirname(img_path), exist_ok=True)
                    with open(img_path, "wb") as f: f.write(b"fake image data")
            else:
                img_path = image_service.generate_image(scene["image_prompt"]["positive"], f"{task_id}_scene_{i+1}.png")
            print(f"  ✅ Image: {img_path}")
            
            # 音频
            print("  Generating Audio...")
            if not os.getenv("DASHSCOPE_API_KEY"):
                # Mock 音频
                audio_path = f"output/audio/scene_{i+1}.mp3"
                os.makedirs(os.path.dirname(audio_path), exist_ok=True)
                with open(audio_path, "wb") as f: f.write(b"fake audio data")
            else:
                audio_path = audio_service.generate_audio(scene["narration"]["text"], "sambert-zhihao-v1", f"{task_id}_scene_{i+1}.mp3")
            print(f"  ✅ Audio: {audio_path}")
            
            # 视频合成
            print("  Composing Video (MoviePy)...")
            try:
                video_path = video_service.create_scene_video(
                    img_path, audio_path, scene["narration"]["text"], scene["duration"], f"{task_id}_scene_{i+1}.mp4"
                )
                print(f"  ✅ Video: {video_path}")
                scene_videos.append(video_path)
            except Exception as e:
                print(f"  ⚠️ Video generation failed: {e}")
        
        # 4. 拼接
        if scene_videos:
            print("\n[4/4] 拼接最终视频...")
            final_path = video_service.concat_videos(scene_videos, f"{task_id}_final.mp4")
            print(f"🎉 最终视频: {final_path}")
        else:
            print("\n⚠️ 没有生成场景视频，跳过拼接")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import subprocess
    asyncio.run(run_integration_test())
