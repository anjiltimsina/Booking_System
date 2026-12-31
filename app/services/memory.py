from typing import Literal

from pydantic import BaseModel
from redis.asyncio import Redis

from app.schemas.analysis import BookingDetails

MAX_MESSAGES = 10
EXPIRY_SECONDS = 24 * 60 * 60


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatMemory:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def get_messages(self, session_id: str) -> list[ChatMessage]:
        items = await self._redis.lrange(self._messages_key(session_id), 0, -1)
        return [ChatMessage.model_validate_json(item) for item in items]

    async def add_exchange(self, session_id: str, question: str, answer: str) -> None:
        key = self._messages_key(session_id)
        messages = [
            ChatMessage(role="user", content=question),
            ChatMessage(role="assistant", content=answer),
        ]
        async with self._redis.pipeline(transaction=True) as pipeline:
            pipeline.rpush(key, *[message.model_dump_json() for message in messages])
            pipeline.ltrim(key, -MAX_MESSAGES, -1)
            pipeline.expire(key, EXPIRY_SECONDS)
            await pipeline.execute()

    async def get_booking_draft(self, session_id: str) -> BookingDetails:
        draft = await self._redis.get(self._booking_key(session_id))
        if draft is None:
            return BookingDetails(name=None, email=None, date=None, time=None)
        return BookingDetails.model_validate_json(draft)

    async def save_booking_draft(self, session_id: str, draft: BookingDetails) -> None:
        await self._redis.set(
            self._booking_key(session_id), draft.model_dump_json(), ex=EXPIRY_SECONDS
        )

    async def clear_booking_draft(self, session_id: str) -> None:
        await self._redis.delete(self._booking_key(session_id))

    @staticmethod
    def _messages_key(session_id: str) -> str:
        return f"chat:{session_id}:messages"

    @staticmethod
    def _booking_key(session_id: str) -> str:
        return f"chat:{session_id}:booking"
