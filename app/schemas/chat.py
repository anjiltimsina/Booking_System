from datetime import date, time
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


class ChatRequest(BaseModel):
    session_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class SourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    filename: str
    chunk_index: int
    score: float


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str
    booking_date: date
    booking_time: time


class ChatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    answer: str
    sources: list[SourceResponse]
    booking: BookingResponse | None
