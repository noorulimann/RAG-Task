# RAG Document Chatbot

Retrieval-augmented chatbot: upload PDF, DOCX, or TXT files, ask questions, and continue with follow-up questions using chat history.

**Stack:** FastAPI, LangChain, ChromaDB, Ollama.

## Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com/) running locally

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

## Setup

```bash
cd RAG-Task
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` if you use different Ollama models or paths.

## Run

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

## Usage

1. Upload one or more `.pdf`, `.docx`, or `.txt` files and click **Index documents**.
2. Ask a question in the chat panel.
3. Ask follow-up questions; prior messages are used for context.
4. Use **New session** to clear uploaded documents and chat history.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `CHAT_MODEL` | `qwen2.5:7b` | Chat model |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model |
| `CHUNK_SIZE` | `1000` | Text chunk size |
| `CHUNK_OVERLAP` | `150` | Chunk overlap |
| `RETRIEVAL_K` | `4` | Chunks retrieved per question |
| `MAX_UPLOAD_MB` | `25` | Max file size |

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/sessions` | Create session |
| `DELETE` | `/api/sessions/{id}` | Delete session |
| `POST` | `/api/ingest` | Upload and index files |
| `POST` | `/api/chat` | Ask a question |
| `GET` | `/api/chat/{id}/history` | Get chat history |

## Project structure

```
backend/     FastAPI app and RAG pipeline
frontend/    Web UI
data/        Chroma index and uploads (created at runtime)
```
