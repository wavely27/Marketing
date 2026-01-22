import os
from dashscope.audio.tts import SpeechSynthesizer
from app.core.config import settings

class AudioService:
    def __init__(self):
        # dashscope sdk 全局配置已在 image_service 中设置，或者可以再次设置
        pass

    def generate_audio(self, text: str, voice: str, output_filename: str) -> str:
        try:
            # 使用 Sambert 模型 (验证通过: sambert-zhihao-v1, sambert-zhichu-v1)
            result = SpeechSynthesizer.call(
                model=voice,
                text=text,
                sample_rate=48000,
                format='mp3'
            )
            
            if result.get_audio_data() is not None:
                file_path = os.path.join(settings.OUTPUT_DIR, "audio", output_filename)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                
                with open(file_path, 'wb') as f:
                    f.write(result.get_audio_data())
                
                return file_path
            
            error_msg = getattr(result, 'message', 'Unknown error')
            raise Exception(f"TTS generation failed: {error_msg}")
            
        except Exception as e:
            print(f"TTS Error: {e}")
            raise

audio_service = AudioService()
