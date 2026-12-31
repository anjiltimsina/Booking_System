from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status

from app.api.dependencies import get_ingestion_service
from app.enums import ChunkingStrategy
from app.schemas.documents import DocumentResponse
from app.services.extraction import ExtractionError
from app.services.ingestion import IngestionService

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_FILENAME_LENGTH = 255

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile,
    chunking_strategy: Annotated[ChunkingStrategy, Form()],
    service: Annotated[IngestionService, Depends(get_ingestion_service)],
) -> DocumentResponse:
    filename = file.filename or ""
    if len(filename) > MAX_FILENAME_LENGTH:
        raise HTTPException(status_code=422, detail="The file name is too long")

    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="The file must be 10 MB or smaller")

    try:
        document = await service.ingest(filename, content, chunking_strategy)
    except ExtractionError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return DocumentResponse.model_validate(document)
