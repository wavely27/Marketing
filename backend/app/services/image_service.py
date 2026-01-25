import os
import time
import requests
from typing import Tuple
from dashscope import ImageSynthesis
from app.core.config import settings
from app.models.cost import ImageUsage

class ImageService:
    def __init__(self):
        self.api_key = settings.DASHSCOPE_API_KEY
        # dashscope sdk 需要设置全局api_key或者在调用时传入
        import dashscope
        dashscope.api_key = self.api_key

    def generate_image(self, prompt: str, output_filename: str) -> Tuple[str, ImageUsage]:
        model_name = 'wanx-v1'
        try:
            rsp = ImageSynthesis.call(
                model=model_name,
                prompt=prompt,
                n=1,
                size='1024*1024',
                style='<anime>'
            )
            
            if rsp.status_code == 200:
                if hasattr(rsp.output, 'results') and len(rsp.output.results) > 0:
                    image_url = rsp.output.results[0].url
                    
                    response = requests.get(image_url)
                    if response.status_code == 200:
                        file_path = os.path.join(settings.OUTPUT_DIR, "images", output_filename)
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        
                        with open(file_path, "wb") as f:
                            f.write(response.content)
                        
                        usage = ImageUsage(
                            model=model_name,
                            count=1
                        )
                        
                        return file_path, usage
            
            raise Exception(f"Image generation failed: {rsp.message}")
            
        except Exception as e:
            print(f"Image Error: {e}")
            raise

image_service = ImageService()
