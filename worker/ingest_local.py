import argparse
import json
import logging
from pathlib import Path

import yaml

from app.config import settings
from app.embeddings import embed_documents
from app.vector import upsert

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_ROOT = PROJECT_ROOT / "Dummy Dataset"
METADATA_FILE = DATASET_ROOT / "metadata" / "documents_metadata.json"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 180
BATCH_SIZE = 32

TENANT = "demo-workspace"
DATASET_OWNER = "dataset-owner-not-a-public-principal"


def load_records():
    records = json.loads(METADATA_FILE.read_text(encoding="utf-8"))

    if not isinstance(records, list):
        raise ValueError("Dataset metadata must contain a list.")

    return records


def read_document(record):
    path = DATASET_ROOT / record["file"]

    if not path.is_file():
        raise FileNotFoundError(f"Document not found: {path}")

    content = path.read_text(encoding="utf-8")

    if not content.startswith("---"):
        raise ValueError(f"Missing YAML front matter: {path}")

    parts = content.split("---", 2)

    if len(parts) != 3:
        raise ValueError(f"Invalid YAML front matter: {path}")

    frontmatter = yaml.safe_load(parts[1]) or {}

    for key in ("doc_id", "version", "status", "classification", "access_roles"):
        if frontmatter.get(key) != record.get(key):
            raise ValueError(
                f"Metadata mismatch in {record['doc_id']}: {key}"
            )

    return parts[2].strip()


def make_chunks(text):
    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - CHUNK_OVERLAP

    return chunks


def map_access_roles(roles):
    mapped = []

    for role in roles:
        if role == "ALL_EMPLOYEES":
            mapped.append("workspace")
        else:
            mapped.append(role)

    return sorted(set(mapped))


def prepare_vectors(records):
    prepared = []

    for record in records:
        body = read_document(record)
        chunks = make_chunks(body)

        if not chunks:
            raise ValueError(f"No content found in {record['doc_id']}")

        allowed_groups = map_access_roles(record["access_roles"])

        for index, chunk in enumerate(chunks):
            metadata = {
                "document_id": record["doc_id"],
                "doc_id": record["doc_id"],
                "title": record["title"],
                "version": str(record["version"]),
                "status": record["status"],
                "classification": record["classification"],
                "department": record["department"],
                "doc_type": record["doc_type"],
                "allowed_groups": allowed_groups,
                "owner_sub": DATASET_OWNER,
                "regions": record.get("regions", []),
                "effective_date": str(record.get("effective_date") or ""),
                "supersedes": str(record.get("supersedes") or ""),
                "superseded_by": str(record.get("superseded_by") or ""),
                "related_docs": record.get("related_docs", []),
                "keywords": record.get("keywords", []),
                "text": chunk,
                "chunk_index": index,
            }

            vector_id = (
                f"{record['doc_id']}:{record['version']}:{index}"
            )

            prepared.append({
                "id": vector_id,
                "text": chunk,
                "metadata": metadata,
            })

        log.info(
            "%s v%s | %s | %s | %d chunks",
            record["doc_id"],
            record["version"],
            record["status"],
            record["classification"],
            len(chunks),
        )

    return prepared


def upload_vectors(prepared):
    total = len(prepared)

    for start in range(0, total, BATCH_SIZE):
        batch = prepared[start:start + BATCH_SIZE]

        texts = [item["text"] for item in batch]
        embeddings = embed_documents(texts)

        if len(embeddings) != len(batch):
            raise RuntimeError(
                f"Embedding count mismatch: got {len(embeddings)} "
                f"for {len(batch)} chunks"
            )

        vectors = []

        for item, embedding in zip(batch, embeddings):
            vectors.append({
                "id": item["id"],
                "values": embedding,
                "metadata": item["metadata"],
            })

        upsert(TENANT, vectors)

        log.info(
            "Uploaded %d/%d vectors",
            min(start + len(batch), total),
            total,
        )


def main():
    parser = argparse.ArgumentParser(
        description="Ingest the local Meridian Axis policy dataset."
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Actually generate embeddings and upload vectors to Pinecone.",
    )
    args = parser.parse_args()

    records = load_records()

    log.info("Loaded %d dataset records.", len(records))

    prepared = prepare_vectors(records)

    active = sum(
        item["metadata"]["status"] == "Active"
        for item in prepared
    )

    superseded = sum(
        item["metadata"]["status"] == "Superseded"
        for item in prepared
    )

    confidential = sum(
        item["metadata"]["classification"] == "Confidential"
        for item in prepared
    )

    log.info("Total chunks: %d", len(prepared))
    log.info("Active document chunks: %d", active)
    log.info("Superseded document chunks: %d", superseded)
    log.info("Confidential document chunks: %d", confidential)

    if not args.upload:
        log.info("DRY RUN: No embeddings generated and nothing uploaded.")
        log.info("Run with --upload only after reviewing this output.")
        return

    s = settings()

    if s.embed_dim != 384:
        raise ValueError(
            f"Expected EMBED_DIM=384, got {s.embed_dim}"
        )

    log.info("Target Pinecone index: %s", s.pinecone_index_name)
    log.info("Target tenant namespace: tenant-%s", TENANT)

    upload_vectors(prepared)

    log.info("Dataset ingestion completed successfully.")


if __name__ == "__main__":
    main()
