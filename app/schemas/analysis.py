from pydantic import BaseModel

from app.enums import Intent


class BookingDetails(BaseModel):
    """Booking fields as written by the LLM. They are not validated yet."""

    name: str | None
    email: str | None
    date: str | None
    time: str | None


class MessageAnalysis(BaseModel):
    intent: Intent
    search_query: str
    booking: BookingDetails
    reply: str
