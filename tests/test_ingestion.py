import pytest

from worker.ingest import chunks


def test_chunks_returns_single_chunk_for_short_text():
    result = list(chunks("Hello enterprise RAG"))

    assert result == ["Hello enterprise RAG"]


def test_chunks_splits_long_text():
    text = "A" * 2500

    result = list(chunks(text, size=1200, overlap=180))

    assert len(result) == 3
    assert all(len(part) <= 1200 for part in result)


def test_chunks_preserves_overlap():
    text = "A" * 2500

    result = list(chunks(text, size=1200, overlap=180))

    assert result[0][-180:] == result[1][:180]


def test_chunks_rejects_invalid_size():
    with pytest.raises(ValueError):
        list(chunks("Hello", size=0))


def test_chunks_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        list(chunks("Hello", size=100, overlap=100))


def test_chunks_empty_text():
    assert list(chunks("")) == []