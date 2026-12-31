from fastapi.concurrency import run_in_threadpool
from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
VECTOR_SIZE = 384


class Embedder:
    def __init__(self) -> None:
        self._model = TextEmbedding(MODEL_NAME)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await run_in_threadpool(self._embed, texts)

    async def embed_query(self, text: str) -> list[float]:
        vectors = await run_in_threadpool(self._embed, [text])
        return vectors[0]

    def _embed(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._model.embed(texts)]
