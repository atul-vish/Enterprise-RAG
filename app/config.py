from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    aws_region: str = ""
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    s3_bucket: str = ""
    database_url: str = ""  # Render PostgreSQL External Database URL
    bedrock_embed_model: str = ""
    bedrock_chat_model: str = ""
    embed_dim: int = 1024
    max_upload_bytes: int = 10485760
    pinecone_api_key: str = ""
    pinecone_index_name: str = ""
    pinecone_cloud: str = "aws"
    pinecone_region: str = ""
    pinecone_ready_timeout: int = 180
    min_relevance: float = 0.25
    hitl_enabled: bool = True
    memory_turns: int = 6
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    # Answers when the main model is rate limited; Groq counts limits per model.
    groq_fallback_model: str = "openai/gpt-oss-20b"
    # Login. Set these in .env; login is refused while any of them is empty.
    session_secret: str = ""
    employee_id: str = ""
    employee_password: str = ""
    executive_id: str = ""
    executive_password: str = ""
    # Which document groups guests may search (comma separated). The safe default
    # only exposes documents tagged "guest". Use "workspace,guest" to let guests
    # search every document.
    guest_groups: str = "guest"


@lru_cache
def settings() -> Settings:
    return Settings()
