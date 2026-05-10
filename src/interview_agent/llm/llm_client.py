from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from interview_agent.core.config import settings
from langchain_core.messages import AIMessage
import logging


class LLMClient:
    def __init__(self):
        self.chat_model = None
        self.embedding_model = None
        self._initialized = False

    async def initialize(self):
        """
        Initializes the chat and embedding models ONCE.
        Safe for concurrent startup calls.
        """
        if self._initialized:
            return
        
        logging.info("Initializing Azure OpenAI Chat + Embedding models...")

        self.chat_model = AzureChatOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            openai_api_version=settings.AZURE_OPENAI_CHAT_MODEL_API_VERSION,
            openai_api_key=settings.AZURE_OPENAI_API_KEY,
            deployment_name=settings.AZURE_OPENAI_CHAT_MODEL_DEPLOYMENT_NAME,
        )

        self.embedding_model = AzureOpenAIEmbeddings(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            deployment=settings.AZURE_OPENAI_EMBEDDING_MODEL_DEPLOYMENT_NAME,
            openai_api_version=settings.AZURE_OPENAI_EMBEDDING_MODEL_API_VERSION,
            openai_api_key=settings.AZURE_OPENAI_API_KEY,
        )

        self._initialized = True
        logging.info("LLM models initialized successfully.")

    def generate_chat_response(self, messages: list) -> AIMessage:
        """
        Generate LLM chat response.
        """
        if not self._initialized:
            raise RuntimeError("LLMService not initialized")

        return self.chat_model.invoke(messages)

    def generate_embedding(self, text: str) -> list[float]:
        """
        Generate embedding vector.
        """
        if not self._initialized:
            raise RuntimeError("LLMService not initialized")

        try:
            return self.embedding_model.embed_query(text)
        except Exception as e:
            logging.error(f"Error generating embedding: {e}")
            raise RuntimeError("Embedding generation failed") from e
