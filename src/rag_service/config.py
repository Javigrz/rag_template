from pydantic_settings import BaseSettings, SettingsConfigDict
import os
from pydantic import BaseModel

class Settings(BaseSettings):
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model_chat: str = os.getenv("OPENAI_MODEL_CHAT", "gpt-4o-mini")
    openai_model_embed: str = os.getenv("OPENAI_MODEL_EMBED", "text-embedding-3-small")

    index_dir: str = os.getenv("INDEX_DIR", "src/rag_service/storage/indices")
    retrieval_k: int = int(os.getenv("RETRIEVAL_K", "4"))
    sla_seconds: float = float(os.getenv("SLA_SECONDS", "5.0"))

    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8082"))

    rag_domains: list[str] = os.getenv("RAG_DOMAINS", "domain_a,domain_b").split(",")

    prompts_path: str = os.getenv("PROMPTS_PATH", "src/rag_service/prompts/prompts.xml")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

class TokenUsage(BaseModel):
    prompt: int = 0
    completion: int = 0