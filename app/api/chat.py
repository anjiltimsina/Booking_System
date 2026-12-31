from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_chat_service
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm import LLMError
from app.services.rag import ChatService

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post("")
async def chat(
    request: ChatRequest, service: Annotated[ChatService, Depends(get_chat_service)]
) -> ChatResponse:
    try:
        result = await service.reply(request.session_id, request.message)
    except LLMError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    return ChatResponse.model_validate(result)
