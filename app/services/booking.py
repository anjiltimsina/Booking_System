import datetime as dt
from dataclasses import dataclass
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import BaseModel, EmailStr, StringConstraints, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Booking
from app.schemas.analysis import BookingDetails
from app.services.memory import ChatMemory

TIMEZONE = ZoneInfo("Asia/Kathmandu")

FIELD_LABELS = {
    "name": "your full name",
    "email": "a valid email address",
    "date": "the interview date",
    "time": "the interview time",
}


class ValidBooking(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: EmailStr
    date: dt.date
    time: dt.time


class IncompleteBookingError(Exception):
    def __init__(self, fields: list[str], message: str) -> None:
        super().__init__(message)
        self.fields = fields


@dataclass(frozen=True)
class BookingOutcome:
    reply: str
    booking: Booking | None


def validate_details(details: BookingDetails, now: dt.datetime) -> ValidBooking:
    try:
        booking = ValidBooking.model_validate(details.model_dump())
    except ValidationError as error:
        fields = [str(item["loc"][0]) for item in error.errors()]
        needed = ", ".join(FIELD_LABELS[field] for field in fields)
        raise IncompleteBookingError(
            fields, f"To book the interview, I still need: {needed}."
        ) from error

    if dt.datetime.combine(booking.date, booking.time, TIMEZONE) <= now:
        raise IncompleteBookingError(
            ["date", "time"], "That time has already passed. Please give a future date and time."
        )
    return booking


class BookingService:
    def __init__(self, session: AsyncSession, memory: ChatMemory) -> None:
        self._session = session
        self._memory = memory

    async def handle(self, session_id: str, details: BookingDetails) -> BookingOutcome:
        draft = await self._memory.get_booking_draft(session_id)
        draft = draft.model_copy(update=details.model_dump(exclude_none=True))

        try:
            valid = validate_details(draft, dt.datetime.now(TIMEZONE))
        except IncompleteBookingError as error:
            # Forget unusable values so the user is asked for them again
            draft = draft.model_copy(update=dict.fromkeys(error.fields))
            await self._memory.save_booking_draft(session_id, draft)
            return BookingOutcome(reply=str(error), booking=None)

        booking = Booking(
            session_id=session_id,
            name=valid.name,
            email=valid.email,
            booking_date=valid.date,
            booking_time=valid.time,
        )
        self._session.add(booking)
        await self._session.commit()
        await self._memory.clear_booking_draft(session_id)

        reply = (
            f"Your interview is booked, {valid.name}: "
            f"{valid.date:%A, %d %B %Y} at {valid.time:%H:%M}."
        )
        return BookingOutcome(reply=reply, booking=booking)
