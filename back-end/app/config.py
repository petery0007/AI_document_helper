from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 阿里云百炼
    DASHSCOPE_API_KEY: str
    LLM_MODEL_NAME: str
    EMBEDDING_MODEL_NAME: str
    RERANK_MODEL_NAME: str

    # Milvus向量库
    MILVUS_HOST: str
    MILVUS_PORT: int
    MILVUS_COLLECTION_NAME: str = "docsmart_docs"

    # SQLite业务库
    DATABASE_URL: str = "sqlite:///./data/docsmart.db"

    # 服务配置
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000

    # RAG核心参数
    TOP_K: int = 4
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

settings = Settings()
