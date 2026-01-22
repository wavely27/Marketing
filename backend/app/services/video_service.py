import os
from app.core.config import settings
from moviepy import *

# 尝试自动定位 ffmpeg
try:
    import imageio_ffmpeg
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    os.environ["IMAGEIO_FFMPEG_EXE"] = ffmpeg_path
    print(f"Using FFmpeg from: {ffmpeg_path}")
except ImportError:
    print("Warning: imageio-ffmpeg not found, relying on system ffmpeg")

class VideoService:
    def create_scene_video(self, image_path: str, audio_path: str, text: str, duration: float, output_filename: str) -> str:
        """
        使用 MoviePy 合成单个场景视频
        """
        output_path = os.path.join(settings.TEMP_DIR, output_filename)
        
        try:
            # 1. 加载音频
            audio_clip = AudioFileClip(audio_path)
            # 视频时长以音频为准，或者取两者最大值
            final_duration = max(duration, audio_clip.duration)
            
            # 2. 创建图片 Clip (MoviePy v2 API)
            img_clip = ImageClip(image_path).with_duration(final_duration)
            
            # 3. 设置音频
            video_clip = img_clip.with_audio(audio_clip)
            
            # 4. 写入文件
            video_clip.write_videofile(
                output_path, 
                fps=24,
                codec='libx264', 
                audio_codec='aac',
                temp_audiofile=os.path.join(settings.TEMP_DIR, f"temp_audio_{output_filename}.m4a"),
                remove_temp=True,
                logger=None
            )
            
            return output_path
            
        except Exception as e:
            print(f"MoviePy Error: {e}")
            raise Exception(f"Video generation failed: {e}")

    def concat_videos(self, video_paths: list[str], output_filename: str) -> str:
        """
        使用 MoviePy 拼接视频
        """
        output_path = os.path.join(settings.OUTPUT_DIR, "video", output_filename)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        try:
            clips = [VideoFileClip(p) for p in video_paths]
            
            # 拼接
            final_clip = concatenate_videoclips(clips)
            
            # 写入
            final_clip.write_videofile(
                output_path,
                fps=24,
                codec='libx264',
                audio_codec='aac',
                logger=None
            )
            
            # 关闭资源
            for c in clips:
                c.close()
                
            return output_path
            
        except Exception as e:
            print(f"MoviePy Concat Error: {e}")
            raise Exception(f"Video concatenation failed: {e}")

video_service = VideoService()
