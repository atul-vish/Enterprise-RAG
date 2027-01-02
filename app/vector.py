import logging
import time
from functools import lru_cache

from pinecone import Pinecone, ServerlessSpec

from app.config import settings
from app.observability import trace

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def index():
    """Return an initialized Pinecone index. Safe for repeated requests in one process."""
    s = settings()
    if not s.pinecone_api_key:
        raise RuntimeError("PINECONE_API_KEY is missing from .env")
    if not s.pinecone_index_name:
        raise RuntimeError("PINECONE_INDEX_NAME is missing from .env")
    pc = Pinecone(api_key=s.pinecone_api_key)
    name = s.pinecone_index_name
    # Describe rather than list: avoids listing every index and works for existing indexes.
    try:
        info = pc.describe_index(name)
    except Exception as exc:
        # Only create on an actual 404; never hide auth/network failures.
        if getattr(exc, "status", None) != 404:
            raise
        log.info(
            "Creating Pinecone index %s (dimension=%d, metric=cosine)",
            name,
            s.embed_dim,
        )
        try:
            pc.create_index(
                name=name,
                dimension=s.embed_dim,
                metric="cosine",
                spec=ServerlessSpec(cloud=s.pinecone_cloud, region=s.pinecone_region),
            )
        except Exception as create_exc:
            # Another process may have created the index concurrently.
            if getattr(create_exc, "status", None) != 409:
                raise
        info = pc.describe_index(name)
    if int(info.dimension) != s.embed_dim:
        raise ValueError(
            f"Pinecone index {name} dimension={info.dimension}, expected {s.embed_dim}. "
            "Use a different index name or matching EMBED_DIM."
        )
    if str(info.metric).lower() != "cosine":
        raise ValueError(
            f"Pinecone index {name} must use cosine metric, got {info.metric}"
        )
    deadline = time.monotonic() + s.pinecone_ready_timeout
    while not pc.describe_index(name).status["ready"]:
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Pinecone index {name} was not ready within {s.pinecone_ready_timeout}s"
            )
        time.sleep(3)
    log.info("Pinecone index %s ready", name)
    return pc.Index(name)


def namespace(tenant):
    return "tenant-" + tenant


@trace("upsert")
def upsert(tenant, records):
    return index().upsert(vectors=records, namespace=namespace(tenant))


@trace("list_documents")
def indexed_documents(tenant, groups, owner):
    """One entry per indexed document version the caller may read, with its passage count."""
    # Any non-zero vector will do: we want every passage, not the closest ones.
    probe = [1.0] + [0.0] * (settings().embed_dim - 1)
    found = {}
    # shortcut: 1000 passages is Pinecone's limit with metadata; page by id beyond that.
    for hit in search(tenant, probe, groups, owner, limit=1000):
        meta = hit["metadata"]
        key = (
            meta.get("document_id") or hit["id"],
            str(meta.get("version", "")),
            meta.get("status", ""),
        )
        entry = found.setdefault(
            key,
            {
                "id": key[0],
                "title": meta.get("title", "Document"),
                "version": key[1],
                "status": key[2],
                "date": meta.get("effective_date"),
                "chunks": 0,
            },
        )
        entry["chunks"] += 1
    return sorted(found.values(), key=lambda d: (d["title"], d["version"]))


@trace("search")
def search(tenant, vector, groups, owner, limit=5):
    acl = {
        "$or": [
            {"allowed_groups": {"$in": list(groups)}},
            {"owner_sub": {"$eq": owner}},
        ]
    }
    result = index().query(
        vector=vector,
        top_k=limit,
        include_metadata=True,
        namespace=namespace(tenant),
        filter=acl,
    )
    return [
        {"id": m.id, "score": m.score, "metadata": m.metadata or {}}
        for m in result.matches
    ]


def delete_document(tenant, ids):
    if ids:
        index().delete(ids=ids, namespace=namespace(tenant))
