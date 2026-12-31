from uuid import uuid4

from qdrant_client import AsyncQdrantClient

from app.services.embeddings import VECTOR_SIZE
from app.services.vector_store import VectorStore


def make_vector(position: int) -> list[float]:
    vector = [0.0] * VECTOR_SIZE
    vector[position] = 1.0
    return vector


async def test_search_finds_only_the_matching_chunk() -> None:
    store = VectorStore(AsyncQdrantClient(":memory:"))
    await store.create_collection()
    await store.add_chunks(
        uuid4(), "prices.txt", ["about price", "about cats"], [make_vector(0), make_vector(1)]
    )

    results = await store.search(make_vector(0), limit=5, min_score=0.5)

    assert [result.text for result in results] == ["about price"]


async def test_deleted_document_is_not_found() -> None:
    store = VectorStore(AsyncQdrantClient(":memory:"))
    await store.create_collection()
    document_id = uuid4()
    await store.add_chunks(document_id, "prices.txt", ["about price"], [make_vector(0)])

    await store.delete_document(document_id)

    assert await store.search(make_vector(0), limit=5, min_score=0.5) == []
