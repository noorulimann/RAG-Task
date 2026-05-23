from pydantic import BaseModel, Field


class SessionOut(BaseModel):
    session_id: str


class IngestOut(BaseModel):
    session_id: str
    files_processed: list[str]
    chunks_added: int


class ChatIn(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=4000)


class ChatOut(BaseModel):
    answer: str


class MessageOut(BaseModel):
    role: str
    content: str


class HistoryOut(BaseModel):
    session_id: str
    messages: list[MessageOut]
