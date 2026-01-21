import json
from typing import Dict, Any, Optional
from huggingface_hub import InferenceClient
from game.src.utils.auth import load_hf_token

class HuggingFaceLLMProvider:
    def __init__(self, model_id: str = "Qwen/Qwen2.5-72B-Instruct"):
        self.token = load_hf_token()
        self.client = InferenceClient(api_key=self.token)
        self.model_id = model_id

    def generate_response(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """
        Generates a JSON response from the LLM based on the game state.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        try:
            response = self.client.chat_completion(
                messages=messages,
                model=self.model_id,
                max_tokens=2048,
                temperature=0.7,
                response_format={"type": "json_object"}  # Qwen support json mode usually, if not we parse text
            )
            
            content = response.choices[0].message.content
            # Clean up potential markdown code blocks if the model adds them despite json_object mode
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            
            return json.loads(content.strip())
        except Exception as e:
            print(f"LLM Generation Error: {e}")
            # Fallback/Error response
            return {
                "ui": {
                    "narration_markdown": f"**System Error**: Failed to generate story. ({str(e)})",
                    "scene_title": "Error",
                    "choices": [{"id": "retry", "label": "Retry Turn"}],
                    "should_generate_image": False
                },
                "state_update": {},
                "mcp_actions": []
            }
