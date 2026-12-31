from dataclasses import dataclass
from itertools import batched
from uuid import UUID, uuid4

from qdrant_client import AsyncQdrantClient, models

from app.services.embeddings import VECTOR_SIZE

COLLECTION_NAME = "document_chunks"
BATCH_SIZE = 200


@dataclass(frozen=True)
class SearchResult:
    text: str
    filename: str
    chunk_index: int
    score: float


class VectorStore:
    def __init__(self, client: AsyncQdrantClient) -> None:
        self._client = client

    async def create_collection(self) -> None:
        if await self._client.collection_exists(COLLECTION_NAME):
            return
        await self._client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(size=VECTOR_SIZE, distance=models.Distance.COSINE),
        )

    async def add_chunks(
        self, document_id: UUID, filename: str, chunks: list[str], vectors: list[list[float]]
    ) -> None:
        points = [
            models.PointStruct(
                id=str(uuid4()),
                vector=vector,
                payload={
                    "document_id": str(document_id),
                    "filename": filename,
                    "chunk_index": index,
                    "text": chunk,
                },
            )
            for index, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
        ]
        for batch in batched(points, BATCH_SIZE):
            await self._client.upsert(collection_name=COLLECTION_NAME, points=list(batch))

    async def delete_document(self, document_id: UUID) -> None:
        await self._client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id", match=models.MatchValue(value=str(document_id))
                    )
                ]
            ),
        )

    async def search(self, vector: list[float], limit: int, min_score: float) -> list[SearchResult]:
        response = await self._client.query_points(
            collection_name=COLLECTION_NAME,
            query=vector,
            limit=limit,
            score_threshold=min_score,
        )
        return [
            SearchResult(
                text=point.payload["text"],
                filename=point.payload["filename"],
                chunk_index=point.payload["chunk_index"],
                score=point.score,
            )
            for point in response.points
            if point.payload
        ]
