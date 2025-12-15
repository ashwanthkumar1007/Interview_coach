"""
This module contains the configuration for the application.

It uses pydantic_settings to load the environment variables from the .env file.

"""

from pydantic import Field
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    """storage class to hold application settings (env variables)."""
    
    # Application Settings
    APP_NAME: str = "Interview Agent"
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    AGENT_REGISTRY_PATH: str = Field(default="config/agent_registry.yaml")

    # -------------- Azure OpenAI Configuration --------------
    AZURE_OPENAI_ENDPOINT: str = Field(..., env="AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_API_KEY: str = Field(..., env="AZURE_OPENAI_API_KEY")   
    
    AZURE_OPENAI_CHAT_MODEL_DEPLOYMENT_NAME: str = Field(..., env="AZURE_OPENAI_CHAT_MODEL_DEPLOYMENT_NAME")
    AZURE_OPENAI_CHAT_MODEL_API_VERSION: str = Field(..., env="AZURE_OPENAI_CHAT_MODEL_API_VERSION")

    
    AZURE_OPENAI_EMBEDDING_MODEL_DEPLOYMENT_NAME: str = Field(..., env="AZURE_OPENAI_EMBEDDING_MODEL_DEPLOYMENT_NAME")
    AZURE_OPENAI_EMBEDDING_MODEL_API_VERSION: str = Field(..., env="AZURE_OPENAI_EMBEDDING_MODEL_API_VERSION")
    
    # ----------------- Database Configuration ------------------
    DB_HOST: str = Field(..., env="DB_HOST")
    DB_PORT: int = Field(..., env="DB_PORT")
    DB_USER: str = Field(..., env="DB_USER")
    DB_PASSWORD: str = Field(..., env="DB_PASSWORD")
    DB_NAME: str = Field(..., env="DB_NAME")
    VECTOR_TABLE_NAME: str = Field(..., env="VECTOR_TABLE_NAME")
    DB_URI: str = Field(..., env="DB_URI")
    # Database Connection Pool Settings
    DB_POOL_MIN: int = Field(default=2, env="DB_POOL_MIN")
    DB_POOL_MAX: int = Field(default=10, env="DB_POOL_MAX")
   
   # Logging Settings
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_DIR: str = Field(default="logs", env="LOG_DIR")
    ENABLE_FILE_LOGGING: bool = Field(default=True, env="ENABLE_FILE_LOGGING")
    ENABLE_JSON_LOGGING: bool = Field(default=False, env="ENABLE_JSON_LOGGING")
    LOG_REQUESTS: bool = Field(default=True, env="LOG_REQUESTS")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = AppSettings()
