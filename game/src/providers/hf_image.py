from typing import Optional
from huggingface_hub import InferenceClient
from game.src.utils.auth import load_hf_token
import base64
from io import BytesIO

class HuggingFaceImageProvider:
    def __init__(self, model_id: str = "Tongyi-MAI/Z-Image-Turbo", provider: str = "fal-ai"):
        self.token = load_hf_token()
        self.client = InferenceClient(api_key=self.token, provider=provider)
        self.model_id = model_id

    def generate_image(self, prompt: str) -> Optional[str]:
        """
        Generates an image and returns it as a base64 data URL.
        """
        try:
            print(f"Generating image for: {prompt[:50]}...")
            image = self.client.text_to_image(
                prompt,
                model=self.model_id,
                width=1024,
                height=1024,
                num_inference_steps=4, # Z-Image-Turbo is fast
                guidance_scale=0.0,
                seed=42, 
            )
            
            # Convert PIL Image to Base64
            buffered = BytesIO()
            image.save(buffered, format="JPEG")
            img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{img_str}"
            
        except Exception as e:
            print(f"Image Generation Error: {e}")
            return None
