from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:////tmp/shopping_agent.db"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 4096
    OPENAI_API_KEY: str | None = None
    OPENAI_BASE_URL: str | None = None
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIM: int = 1536
    SEARCH_TOP_K: int = 20
    RERANK_TOP_N: int = 10
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    SEED_DATA: bool = True

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
