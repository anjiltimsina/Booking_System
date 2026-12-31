from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.enums import ChunkingStrategy, DocumentStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    chunking_strategy: ChunkingStrategy
    chunk_count: int
    status: DocumentStatus
    created_at: datetime
