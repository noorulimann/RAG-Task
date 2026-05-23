import shutil
from uuid import uuid4

import chromadb
from langchain_chroma import Chroma
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage
from langchain_ollama import OllamaEmbeddings

from backend.config import settings


class SessionChatHistory(BaseChatMessageHistory):
    def __init__(self, session_id: str):
        self.session_id = session_id
        self._messages: list = []

    @property
    def messages(self):
        return self._messages

    def add_user_message(self, content: str) -> None:
        self._messages.append(HumanMessage(content=content))

    def add_ai_message(self, content: str) -> None:
        self._messages.append(AIMessage(content=content))

    def clear(self) -> None:
        self._messages.clear()


class SessionManager:
    def __init__(self):
        self._histories: dict[str, SessionChatHistory] = {}
        self._doc_counts: dict[str, int] = {}
        self._stores: dict[str, Chroma] = {}
        self._embeddings = OllamaEmbeddings(
            base_url=settings.ollama_base_url,
            model=settings.embedding_model,
        )
        settings.chroma_dir.mkdir(parents=True, exist_ok=True)
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        self._chroma_client = chromadb.PersistentClient(path=str(settings.chroma_dir))

    def create_session(self) -> str:
        session_id = str(uuid4())
        self._histories[session_id] = SessionChatHistory(session_id)
        self._doc_counts[session_id] = 0
        return session_id

    def session_exists(self, session_id: str) -> bool:
        return session_id in self._histories

    def get_history(self, session_id: str) -> SessionChatHistory:
        if session_id not in self._histories:
            raise KeyError(session_id)
        return self._histories[session_id]

    def _collection_name(self, session_id: str) -> str:
        return f"sess_{session_id.replace('-', '')}"

    def get_vectorstore(self, session_id: str) -> Chroma:
        if session_id not in self._stores:
            self._stores[session_id] = Chroma(
                client=self._chroma_client,
                collection_name=self._collection_name(session_id),
                embedding_function=self._embeddings,
            )
        return self._stores[session_id]

    def chunk_count(self, session_id: str) -> int:
        name = self._collection_name(session_id)
        try:
            return self._chroma_client.get_collection(name).count()
        except Exception:
            return 0

    def document_count(self, session_id: str) -> int:
        return self._doc_counts.get(session_id, 0)

    def record_documents(self, session_id: str, count: int) -> None:
        self._doc_counts[session_id] = self._doc_counts.get(session_id, 0) + count

    def delete_session(self, session_id: str) -> None:
        name = self._collection_name(session_id)
        try:
            self._chroma_client.delete_collection(name)
        except Exception:
            pass

        self._stores.pop(session_id, None)

        upload_path = settings.upload_dir / session_id
        if upload_path.exists():
            shutil.rmtree(upload_path)

        self._histories.pop(session_id, None)
        self._doc_counts.pop(session_id, None)


session_manager = SessionManager()
