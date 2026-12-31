from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api import chat, documents
from app.config import get_settings
from app.db.session import create_tables
from app.services.embeddings import Embedder
from app.services.llm import LLMClient
from app.services.memory import ChatMemory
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

    redis = Redis.from_url(settings.redis_url)
    app.state.memory = ChatMemory(redis)

    openai = AsyncOpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key.get_secret_value(),
        timeout=30,
    )
    app.state.llm = LLMClient(openai, settings.llm_model)

    app.state.embedder = Embedder()

    yield

    await openai.close()
    await redis.aclose()
    await qdrant.close()
    await engine.dispose()


app = FastAPI(title="RAG Booking API", version="0.1.0", lifespan=lifespan)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
