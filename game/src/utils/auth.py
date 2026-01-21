import os
from pathlib import Path

def load_hf_token() -> str:
    """
    Load Hugging Face token from environment variable or local file.
    """
    # 优先用环境变量（更常见于服务器部署）
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")
    if token:
        return token.strip()
    
    # 否则读 ~/.huggingface/token
    try:
        token_path = Path("~/.huggingface/token").expanduser()
        if token_path.exists():
            return token_path.read_text().strip()
    except Exception:
        pass
        
    print("Warning: No Hugging Face token found. API calls may fail.")
    return ""
