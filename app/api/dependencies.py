from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.booking import BookingService
from app.services.ingestion import IngestionService
from app.services.rag import ChatService


def get_ingestion_service(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> IngestionService:
    state = request.app.state
    return IngestionService(session, state.embedder, state.vector_store)


def get_chat_service(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> ChatService:
    state = request.app.state
    return ChatService(
        llm=state.llm,
        memory=state.memory,
        embedder=state.embedder,
        vector_store=state.vector_store,
        booking_service=BookingService(session, state.memory),
    )
