import chromadb
from chromadb.config import Settings
from langchain_core.embeddings import Embeddings
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings

from core.config import settings


class UnavailableEmbeddings(Embeddings):
    def __init__(self, reason: str):
        self.reason = reason

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise RuntimeError(self.reason)

    def embed_query(self, text: str) -> list[float]:
        raise RuntimeError(self.reason)


def get_embeddings():
    provider = (settings.EMBEDDING_PROVIDER or "ollama").lower()

    if provider == "openai":
        api_key = settings.EMBEDDING_API_KEY or settings.OPENAI_API_KEY
        if not api_key:
            return UnavailableEmbeddings(
                "Remote embedding is enabled, but no embedding API key is configured. "
                "Set EMBEDDING_API_KEY or OPENAI_API_KEY in backend/.env."
            )
        return OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL or "text-embedding-3-small",
            api_key=api_key,
            base_url=settings.EMBEDDING_BASE_URL or settings.OPENAI_BASE_URL,
            timeout=20,
            max_retries=0,
        )

    if provider == "ollama":
        return OllamaEmbeddings(
            model=settings.EMBEDDING_MODEL or "bge-m3",
            base_url=settings.OLLAMA_BASE_URL,
        )

    raise ValueError(
        f"Unsupported embedding provider: {settings.EMBEDDING_PROVIDER}. "
        "Use 'ollama' or 'openai'."
    )


client = chromadb.PersistentClient(
    path=settings.CHROMA_PATH,
    settings=Settings(anonymized_telemetry=False),
)

hand_book_vector_store = Chroma(
    collection_name="handbook",
    persist_directory=settings.CHROMA_PATH,
    embedding_function=get_embeddings(),
    client=client,
    create_collection_if_not_exists=True,
)
