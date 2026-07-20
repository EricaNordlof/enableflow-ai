from __future__ import annotations
import os
from dataclasses import dataclass

def as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1","true","yes","on"}

@dataclass(frozen=True)
class Settings:
    ai_provider: str = os.getenv("AI_PROVIDER","demo").strip().lower()
    openai_base_url: str = os.getenv("OPENAI_COMPATIBLE_BASE_URL","https://api.openai.com/v1").rstrip("/")
    openai_api_key: str = os.getenv("OPENAI_API_KEY","")
    openai_model: str = os.getenv("OPENAI_MODEL","gpt-4.1-mini")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL","http://localhost:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL","qwen2.5:3b")
    use_qdrant: bool = as_bool(os.getenv("USE_QDRANT"), False)
    qdrant_url: str = os.getenv("QDRANT_URL","http://localhost:6333").rstrip("/")
    qdrant_collection: str = os.getenv("QDRANT_COLLECTION","enableflow_knowledge")
    top_k: int = int(os.getenv("TOP_K","4"))

settings = Settings()
