from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.ingestion import IngestionService


def get_ingestion_service(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> IngestionService:
    state = request.app.state
    return IngestionService(session, state.embedder, state.vector_store)