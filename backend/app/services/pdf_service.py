"""PDF processing: extract text, chunk, and Q&A (FAISS locally / BM25 on Render)."""

import uuid
from dataclasses import dataclass, field
from typing import Any

import fitz  # PyMuPDF
from fastapi import HTTPException, UploadFile, status
from rank_bm25 import BM25Okapi

from app.config import get_settings
from app.services.ai_service import ai_service
from app.utils.chunking import chunk_text

settings = get_settings()


@dataclass
class PdfStore:
    """In-memory store for a single uploaded PDF."""

    pdf_id: str
    filename: str
    chunks: list[str] = field(default_factory=list)
    bm25: BM25Okapi | None = None
    index: Any = None  # faiss index for local/ollama mode
    summary: str = ""


_pdf_stores: dict[str, PdfStore] = {}


def extract_pdf_text(file_bytes: bytes) -> str:
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(pages).strip()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read PDF: {exc}",
        ) from exc


def _build_faiss_index(chunks: list[str], embeddings: list[list[float]]):
    import faiss
    import numpy as np

    vectors = np.array(embeddings, dtype=np.float32)
    index = faiss.IndexFlatL2(vectors.shape[1])
    index.add(vectors)
    return index


def _retrieve_chunks_bm25(store: PdfStore, question: str, k: int = 4) -> list[str]:
    if not store.bm25 or not store.chunks:
        return []
    scores = store.bm25.get_scores(question.lower().split())
    k = min(k, len(store.chunks))
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    results = [store.chunks[i] for i in ranked if scores[i] > 0]
    return results or store.chunks[:k]


async def process_pdf_upload(file: UploadFile) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF files are allowed")

    file_bytes = await file.read()
    if len(file_bytes) > 20 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PDF must be under 20 MB")

    text = extract_pdf_text(file_bytes)
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No text found in PDF")

    chunks = chunk_text(text)
    pdf_id = str(uuid.uuid4())

    summary_input = "\n".join(chunks[:3])
    summary = await ai_service.chat_complete(
        [{"role": "user", "content": f"Summarize this document briefly:\n\n{summary_input}"}],
        mode="assistant",
    )

    if settings.is_cloud_mode:
        tokenized = [c.lower().split() for c in chunks]
        store = PdfStore(
            pdf_id=pdf_id,
            filename=file.filename,
            chunks=chunks,
            bm25=BM25Okapi(tokenized),
            summary=summary,
        )
    else:
        embeddings = await ai_service.get_embeddings(chunks)
        store = PdfStore(
            pdf_id=pdf_id,
            filename=file.filename,
            chunks=chunks,
            index=_build_faiss_index(chunks, embeddings),
            summary=summary,
        )

    _pdf_stores[pdf_id] = store

    return {
        "pdf_id": pdf_id,
        "filename": file.filename,
        "chunk_count": len(chunks),
        "summary": summary,
    }


async def ask_pdf(pdf_id: str, question: str) -> dict:
    store = _pdf_stores.get(pdf_id)
    if not store or not store.chunks:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF not found. Please re-upload.")

    if store.bm25:
        relevant_chunks = _retrieve_chunks_bm25(store, question)
    else:
        import numpy as np

        query_embedding = await ai_service.get_embeddings([question], task_type="retrieval_query")
        query_vector = np.array(query_embedding, dtype=np.float32)
        k = min(4, len(store.chunks))
        _, indices = store.index.search(query_vector, k)
        relevant_chunks = [store.chunks[i] for i in indices[0] if i < len(store.chunks)]

    context = "\n\n---\n\n".join(relevant_chunks)

    answer = await ai_service.chat_complete(
        [
            {
                "role": "user",
                "content": (
                    f"Based on the following document excerpts, answer the question.\n\n"
                    f"Document excerpts:\n{context}\n\n"
                    f"Question: {question}\n\n"
                    f"If the answer is not in the excerpts, say so clearly."
                ),
            }
        ],
        mode="assistant",
    )

    return {
        "pdf_id": pdf_id,
        "question": question,
        "answer": answer,
        "sources": relevant_chunks,
    }


def get_pdf_summary(pdf_id: str) -> dict:
    store = _pdf_stores.get(pdf_id)
    if not store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF not found")
    return {"pdf_id": pdf_id, "filename": store.filename, "summary": store.summary}
