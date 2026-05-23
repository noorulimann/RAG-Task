import shutil
from pathlib import Path

from fastapi import HTTPException, UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import settings
from backend.loaders import ALLOWED_EXTENSIONS, load_file
from backend.store import session_manager


async def ingest_files(session_id: str, files: list[UploadFile]) -> tuple[list[str], int]:
    if not session_manager.session_exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    session_dir = settings.upload_dir / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    all_chunks = []
    processed = []

    for upload in files:
        if not upload.filename:
            continue

        ext = Path(upload.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {ext}. Allowed: pdf, docx, txt",
            )

        data = await upload.read()
        if len(data) > max_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"{upload.filename} exceeds {settings.max_upload_mb} MB limit",
            )
        if not data:
            raise HTTPException(status_code=400, detail=f"{upload.filename} is empty")

        dest = session_dir / Path(upload.filename).name
        dest.write_bytes(data)

        try:
            docs = load_file(dest)
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Could not read {upload.filename}: {exc}",
            ) from exc

        for doc in docs:
            doc.metadata["session_id"] = session_id

        chunks = splitter.split_documents(docs)
        if not chunks:
            raise HTTPException(
                status_code=422,
                detail=f"No text extracted from {upload.filename}",
            )

        all_chunks.extend(chunks)
        processed.append(upload.filename)

    if not processed:
        raise HTTPException(status_code=400, detail="No valid files to process")

    store = session_manager.get_vectorstore(session_id)
    store.add_documents(all_chunks)
    session_manager.record_documents(session_id, len(processed))

    return processed, len(all_chunks)
