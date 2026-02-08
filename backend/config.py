import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1] 
load_dotenv(ROOT / ".env") 

@dataclass(frozen=True)
class Settings:
    text_model: str = os.getenv("OPENAI_TEXT_MODEL", "gpt-4o-mini")
    image_model: str = os.getenv("OPENAI_IMAGE_MODEL", "dall-e-3")
    timeout: int = int(os.getenv("OPENAI_TIMEOUT_S", "120"))
    api_key: str = os.getenv("OPENAI_API_KEY", "")

settings = Settings()
