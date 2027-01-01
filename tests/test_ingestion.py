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

def test_uploaded_document_is_retrievable(monkeypatch):
    from unittest.mock import MagicMock

    from app import graph
    from worker import ingest

    doc = {
        "id": "d1",
        "tenant_id": "t",
        "title": "notes.txt",
        "owner_sub": "u",
        "allowed_groups": ["workspace"],
        "status": "pending",
        "current_version": 1,
    }
    conn = MagicMock()
    conn.__enter__.return_value.execute.return_value.fetchone.return_value = doc
    s3 = MagicMock()
    s3.get_object.return_value = {"ContentLength": 5, "Body": MagicMock()}
    s3.get_object.return_value["Body"].read.return_value = b"hello"
    stored = []
    monkeypatch.setattr(ingest, "connection", lambda: conn)
    monkeypatch.setattr(ingest, "client", lambda _: s3)
    monkeypatch.setattr(ingest, "embed_documents", lambda texts: [[0.0]] * len(texts))
    monkeypatch.setattr(ingest, "upsert", lambda _, vectors: stored.extend(vectors))

    ingest.process_s3_key("tenants/t/incoming/d1/v1.txt")

    hits = [{"id": v["id"], "score": 1.0, "metadata": v["metadata"]} for v in stored]
    monkeypatch.setattr(graph, "embed_query", lambda _: [0.0])
    monkeypatch.setattr(graph, "search", lambda *a, **k: hits)
    found = graph.retrieve({"principal": MagicMock(), "question": "What do my notes say?"})

    assert [(s["document_id"], s["version"], s["status"]) for s in found["sources"]] == [
        ("d1", "1", "Active")
    ]


def test_third_chunk_of_a_document_reaches_the_model():
    from app.graph import group_by_document

    hits = [
        {"id": str(i), "score": 1 - i / 10, "metadata": {"document_id": "d", "text": str(i)}}
        for i in range(4)
    ]

    assert [c["text"] for c in group_by_document(hits)[0]["chunks"]] == ["0", "1", "2"]
