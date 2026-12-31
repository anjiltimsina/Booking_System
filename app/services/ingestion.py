from hashlib import sha256

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document
from app.enums import ChunkingStrategy, DocumentStatus
from app.services.chunking import chunk_text
from app.services.embeddings import Embedder
from app.services.extraction import extract_text
from app.services.vector_store import VectorStore


class IngestionService:
    def __init__(
        self, session: AsyncSession, embedder: Embedder, vector_store: VectorStore
    ) -> None:
        self._session = session
        self._embedder = embedder
        self._vector_store = vector_store

    async def ingest(self, filename: str, content: bytes, strategy: ChunkingStrategy) -> Document:
        text = await run_in_threadpool(extract_text, filename, content)
        chunks = chunk_text(text, strategy)
        document = await self._start_document(filename, content, strategy)

        try:
            vectors = await self._embedder.embed_documents(chunks)
            await self._vector_store.delete_document(document.id)
            await self._vector_store.add_chunks(document.id, filename, chunks, vectors)
        except Exception:
            document.status = DocumentStatus.FAILED
            await self._session.commit()
            raise

        document.status = DocumentStatus.COMPLETED
        document.chunk_count = len(chunks)
        await self._session.commit()
        return document

    async def _start_document(
        self, filename: str, content: bytes, strategy: ChunkingStrategy
    ) -> Document:
        file_hash = sha256(content).hexdigest()
        document = await self._session.scalar(
            select(Document).where(Document.file_hash == file_hash)
        )
        if document is None:
            document = Document(file_hash=file_hash)
            self._session.add(document)

        document.filename = filename
        document.chunking_strategy = strategy
        document.chunk_count = 0
        document.status = DocumentStatus.PROCESSING
        await self._session.commit()
        return document
