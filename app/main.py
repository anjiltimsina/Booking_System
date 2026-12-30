from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api import documents
from app.config import get_settings
from app.db.session import create_tables
from app.services.embeddings import Embedder
from app.services.vector_store import VectorStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()

    engine = create_async_engine(settings.database_url)
    await create_tables(engine)
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)

    qdrant = AsyncQdrantClient(url=settings.qdrant_url)
    app.state.vector_store = VectorStore(qdrant)
    await app.state.vector_store.create_collection()

    app.state.embedder = Embedder()

    yield

    await qdrant.close()
    await engine.dispose()


app = FastAPI(title="RAG Booking API", version="0.1.0", lifespan=lifespan)
app.include_router(documents.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}