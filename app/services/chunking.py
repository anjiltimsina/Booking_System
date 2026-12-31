import re

from app.enums import ChunkingStrategy

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def chunk_text(text: str, strategy: ChunkingStrategy) -> list[str]:
    if strategy is ChunkingStrategy.FIXED:
        return chunk_fixed(text)
    return chunk_by_sentence(text)


def chunk_fixed(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")

    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + size])
        if start + size >= len(text):
            break
        start += size - overlap
    return chunks


def chunk_by_sentence(text: str, max_size: int = CHUNK_SIZE) -> list[str]:
    chunks: list[str] = []
    current = ""

    for sentence in SENTENCE_END.split(text):
        if current and len(current) + 1 + len(sentence) > max_size:
            chunks.append(current)
            current = ""

        if len(sentence) > max_size:
            # A single sentence longer than the limit has to be cut
            chunks.extend(chunk_fixed(sentence, size=max_size, overlap=0))
        else:
            current = f"{current} {sentence}" if current else sentence

    if current:
        chunks.append(current)
    return chunks
