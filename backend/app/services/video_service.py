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
    def create_scene_video(self, image_path: str, audio_path: str, text: str, duration: float, output_filename: str, add_subtitle: bool = True) -> str:
        """
        使用 MoviePy 合成单个场景视频
        
        参数:
            image_path: 背景图片路径
            audio_path: 音频文件路径
            text: 旁白文字（用于生成字幕）
            duration: 视频时长（以音频实际时长为准）
            output_filename: 输出文件名
            add_subtitle: 是否添加字幕，默认为 True
        """
        output_path = os.path.join(settings.TEMP_DIR, output_filename)
        
        try:
            # 1. 加载音频
            audio_clip = AudioFileClip(audio_path)
            # 视频时长以音频为准
            final_duration = audio_clip.duration
            
            # 2. 创建图片 Clip (MoviePy v2 API)
            img_clip = ImageClip(image_path).with_duration(final_duration)
            
            # 3. 添加字幕（如果启用且有文本）
            if add_subtitle and text and text.strip():
                subtitle_clip = self._create_subtitle_clip(text, final_duration, img_clip.size)
                video_clip = CompositeVideoClip([img_clip, subtitle_clip])
            else:
                video_clip = img_clip
            
            # 4. 设置音频
            video_clip = video_clip.with_audio(audio_clip)
            
            # 5. 写入文件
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
    
    def _create_subtitle_clip(self, text: str, duration: float, video_size: tuple) -> TextClip:
        """
        创建字幕 Clip
        
        参数:
            text: 字幕文本
            duration: 字幕持续时间
            video_size: 视频尺寸 (width, height)
        
        返回:
            TextClip 对象
        """
        video_width, video_height = video_size
        
        # 字幕样式配置
        font_size = max(24, int(video_height * 0.035))
        margin_bottom = int(video_height * 0.08)
        max_width = int(video_width * 0.85)
        
        # 对长文本进行换行处理
        wrapped_text = self._wrap_text(text, max_chars_per_line=25)
        
        try:
            subtitle = TextClip(
                text=wrapped_text,
                font_size=font_size,
                color='white',
                stroke_color='black',
                stroke_width=2,
                font='SimHei',
                method='caption',
                size=(max_width, None),
                text_align='center'
            )
        except Exception:
            # 如果 SimHei 字体不可用，尝试使用系统默认字体
            try:
                subtitle = TextClip(
                    text=wrapped_text,
                    font_size=font_size,
                    color='white',
                    stroke_color='black',
                    stroke_width=2,
                    method='caption',
                    size=(max_width, None),
                    text_align='center'
                )
            except Exception as e:
                print(f"Subtitle creation failed: {e}")
                # 返回一个空的透明 clip 作为 fallback
                return ColorClip(size=(1, 1), color=(0, 0, 0, 0)).with_duration(duration)
        
        # 设置字幕位置（底部居中）和持续时间
        subtitle = subtitle.with_duration(duration)
        subtitle = subtitle.with_position(('center', video_height - margin_bottom - subtitle.size[1]))
        
        return subtitle
    
    def _wrap_text(self, text: str, max_chars_per_line: int = 25) -> str:
        """
        对文本进行换行处理
        
        参数:
            text: 原始文本
            max_chars_per_line: 每行最大字符数
        
        返回:
            换行后的文本
        """
        if len(text) <= max_chars_per_line:
            return text
        
        lines = []
        current_line = ""
        
        for char in text:
            current_line += char
            if len(current_line) >= max_chars_per_line:
                # 在标点符号处优先换行
                if char in '，。！？、；：""''':
                    lines.append(current_line)
                    current_line = ""
                elif len(current_line) > max_chars_per_line + 5:
                    # 超过阈值强制换行
                    lines.append(current_line)
                    current_line = ""
        
        if current_line:
            lines.append(current_line)
        
        return '\n'.join(lines)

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
