from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from langchain_core.messages import HumanMessage

from backend.ingest import ingest_files
from backend.rag import ask
from backend.schemas import (
    ChatIn,
    ChatOut,
    HistoryOut,
    IngestOut,
    MessageOut,
    SessionOut,
)
from backend.store import session_manager

router = APIRouter(prefix="/api")


@router.post("/sessions", response_model=SessionOut)
def create_session():
    return SessionOut(session_id=session_manager.create_session())


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    if not session_manager.session_exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    session_manager.delete_session(session_id)
    return {"ok": True}


@router.post("/ingest", response_model=IngestOut)
async def ingest(
    session_id: str = Form(...),
    files: list[UploadFile] = File(...),
):
    if not session_manager.session_exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    processed, chunk_count = await ingest_files(session_id, files)
    return IngestOut(
        session_id=session_id,
        files_processed=processed,
        chunks_added=chunk_count,
    )


@router.post("/chat", response_model=ChatOut)
def chat(body: ChatIn):
    if not session_manager.session_exists(body.session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    answer = ask(body.session_id, body.message.strip())
    return ChatOut(answer=answer)


@router.get("/chat/{session_id}/history", response_model=HistoryOut)
def chat_history(session_id: str):
    if not session_manager.session_exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    history = session_manager.get_history(session_id)
    messages = [
        MessageOut(
            role="user" if isinstance(m, HumanMessage) else "assistant",
            content=str(m.content),
        )
        for m in history.messages
    ]
    return HistoryOut(session_id=session_id, messages=messages)
