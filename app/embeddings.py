from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIMENSION = 384

# BGE retrieval instruction for search queries.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    return TextEmbedding(model_name=MODEL_NAME)


def embed_query(text: str) -> list[float]:
    """Generate an embedding for a user's search query."""
    if not text or not text.strip():
        raise ValueError("Query cannot be empty.")

    vector = next(get_model().embed([QUERY_PREFIX + text.strip()]))

    result = vector.tolist()

    if len(result) != EMBEDDING_DIMENSION:
        raise ValueError(f"Expected 384 dimensions, got {len(result)}")

    return result


def embed_document(text: str) -> list[float]:
    """Generate an embedding for a document chunk."""
    if not text or not text.strip():
        raise ValueError("Document text cannot be empty.")

    vector = next(get_model().embed([text.strip()]))
    result = vector.tolist()

    if len(result) != EMBEDDING_DIMENSION:
        raise ValueError(f"Expected 384 dimensions, got {len(result)}")

    return result


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for multiple document chunks."""
    if not texts:
        return []

    vectors = get_model().embed([text.strip() for text in texts])

    results = [vector.tolist() for vector in vectors]

    if any(len(vector) != EMBEDDING_DIMENSION for vector in results):
        raise ValueError("Unexpected embedding dimension.")

    return results
