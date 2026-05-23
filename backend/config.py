from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    chat_model: str = "qwen2.5:7b"
    embedding_model: str = "nomic-embed-text"

    chroma_dir: Path = Path("./data/chroma")
    upload_dir: Path = Path("./data/uploads")

    chunk_size: int = 1000
    chunk_overlap: int = 150
    retrieval_k: int = 4
    max_upload_mb: int = 25


settings = Settings()
