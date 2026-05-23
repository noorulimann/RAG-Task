from functools import lru_cache

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from backend.config import settings
from backend.store import session_manager

PROMPT = ChatPromptTemplate.from_template(
    "Answer using only the document excerpts below. "
    "If the answer is not in the excerpts, say you could not find it in the uploaded documents. "
    "Be concise.\n\n"
    "Excerpts:\n{context}\n\n"
    "Question: {question}"
)


@lru_cache
def _llm() -> ChatOllama:
    return ChatOllama(
        base_url=settings.ollama_base_url,
        model=settings.chat_model,
        temperature=0.1,
    )


def _retrieval_query(question: str, history: list) -> str:
    if not history:
        return question

    last_user = None
    last_ai = None
    for msg in reversed(history):
        if isinstance(msg, HumanMessage) and last_user is None:
            last_user = msg.content
        elif isinstance(msg, AIMessage) and last_ai is None:
            last_ai = msg.content
        if last_user and last_ai:
            break

    if not last_user:
        return question

    return (
        f"Previous question: {last_user}\n"
        f"Previous answer: {last_ai or ''}\n"
        f"Follow-up question: {question}"
    )


def _format_context(docs) -> str:
    parts = []
    for doc in docs:
        source = doc.metadata.get("source", "document")
        parts.append(f"[{source}]\n{doc.page_content.strip()}")
    return "\n\n".join(parts)


def ask(session_id: str, question: str) -> str:
    if session_manager.chunk_count(session_id) == 0:
        return "Upload and index a PDF, DOCX, or TXT file before asking questions."

    history = session_manager.get_history(session_id)
    store = session_manager.get_vectorstore(session_id)

    query = _retrieval_query(question, history.messages)
    docs = store.similarity_search(query, k=settings.retrieval_k)
    context = _format_context(docs)

    chain = PROMPT | _llm() | StrOutputParser()
    answer = chain.invoke({"context": context, "question": question}).strip()

    history.add_user_message(question)
    history.add_ai_message(answer)
    return answer
