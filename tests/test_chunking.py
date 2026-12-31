import pytest

from app.services.chunking import chunk_by_sentence, chunk_fixed


def test_fixed_chunks_overlap() -> None:
    chunks = chunk_fixed("abcdefghij", size=4, overlap=1)

    assert chunks == ["abcd", "defg", "ghij"]


def test_fixed_rejects_overlap_as_large_as_size() -> None:
    with pytest.raises(ValueError):
        chunk_fixed("abc", size=4, overlap=4)


def test_sentences_are_kept_whole() -> None:
    chunks = chunk_by_sentence("I like tea. She likes coffee. We both like cake.", max_size=30)

    assert chunks == ["I like tea. She likes coffee.", "We both like cake."]


def test_sentence_longer_than_limit_is_cut() -> None:
    chunks = chunk_by_sentence("Hi. " + "x" * 25, max_size=10)

    assert chunks == ["Hi.", "x" * 10, "x" * 10, "x" * 5]
