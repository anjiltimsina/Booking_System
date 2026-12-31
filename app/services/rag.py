import datetime as dt
from dataclasses import dataclass, field

from app.db.models import Booking
from app.enums import Intent
from app.services.booking import TIMEZONE, BookingService
from app.services.embeddings import Embedder
from app.services.llm import LLMClient
from app.services.memory import ChatMemory, ChatMessage
from app.services.vector_store import SearchResult, VectorStore

MAX_CHUNKS = 5
MIN_SCORE = 0.55

NOT_FOUND_REPLY = "I could not find anything about that in the uploaded documents."
DEFAULT_REPLY = "You can ask me about the uploaded documents or book an interview."


@dataclass(frozen=True)
class ChatResult:
    answer: str
    sources: list[SearchResult] = field(default_factory=list)
    booking: Booking | None = None


class ChatService:
    def __init__(
        self,
        llm: LLMClient,
        memory: ChatMemory,
        embedder: Embedder,
        vector_store: VectorStore,
        booking_service: BookingService,
    ) -> None:
        self._llm = llm
        self._memory = memory
        self._embedder = embedder
        self._vector_store = vector_store
        self._booking_service = booking_service

    async def reply(self, session_id: str, message: str) -> ChatResult:
        history = await self._memory.get_messages(session_id)
        today = dt.datetime.now(TIMEZONE).date()
        analysis = await self._llm.analyse(history, message, today)

        if analysis.intent is Intent.BOOKING:
            outcome = await self._booking_service.handle(session_id, analysis.booking)
            result = ChatResult(answer=outcome.reply, booking=outcome.booking)
        elif analysis.intent is Intent.QUESTION:
            result = await self._answer_question(history, message, analysis.search_query or message)
        else:
            result = ChatResult(answer=analysis.reply or DEFAULT_REPLY)

        await self._memory.add_exchange(session_id, message, result.answer)
        return result

    async def _answer_question(
        self, history: list[ChatMessage], message: str, search_query: str
    ) -> ChatResult:
        vector = await self._embedder.embed_query(search_query)
        sources = await self._vector_store.search(vector, limit=MAX_CHUNKS, min_score=MIN_SCORE)
        if not sources:
            return ChatResult(answer=NOT_FOUND_REPLY)

        extracts = [source.text for source in sources]
        answer = await self._llm.answer(history, message, extracts)
        return ChatResult(answer=answer, sources=sources)
