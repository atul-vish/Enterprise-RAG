import calendar
import re
from collections import OrderedDict
from datetime import date, datetime
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.config import settings
from app.embeddings import embed_query
from app.guardrails import check_evidence, check_input, check_output
from app.llm import answer
from app.observability import trace
from app.vector import search

# ============================================================
# CONFIGURATION
# ============================================================

CANDIDATE_LIMIT = 10
MAX_DOCUMENTS = 5
MAX_CHUNKS_PER_DOCUMENT = 3


# ============================================================
# GRAPH STATE
# ============================================================


class State(TypedDict, total=False):
    question: str
    principal: Any
    passages: list
    answer: str
    evidence_status: str
    citations: list
    sources: list
    status: str
    history: list
    retrieval_mode: str


# ============================================================
# RETRIEVAL INTENT DETECTION
# ============================================================


def detect_retrieval_mode(question: str) -> str:
    """
    Detect whether a question requires current, historical,
    or comparative policy evidence.

    Modes:
        current     -> Active documents only
        historical  -> Active + Superseded documents
        comparison  -> Active + Superseded documents
    """

    q = question.lower().strip()

    # Explicit request for Active policies takes priority.
    if re.search(r"\bactive policies\b", q):
        return "current"

    comparison_patterns = [
        r"\bcompared with\b",
        r"\bcompare\b",
        r"\bcomparison\b",
        r"\bwhat was .* before\b",
        r"\bpreviously\b",
        r"\bhow did .* change\b",
        r"\bwhat changed\b",
        r"\bincrease\b",
        r"\bdecrease\b",
        r"\brevised\b",
        r"\bold limit\b",
        r"\bprevious limit\b",
        r"\bhow much .* (?:increase|decrease|change)",
        r"\bfrom .* to\b",
    ]

    if any(re.search(pattern, q) for pattern in comparison_patterns):
        return "comparison"

    historical_patterns = [
        r"\bas of\b",
        r"\bin (?:january|february|march|april|may|june|"
        r"july|august|september|october|november|december) \d{4}\b",
        r"\bhistorical\b",
        r"\bsuperseded\b",
        r"\bprevious version\b",
        r"\bversion \d+(?:\.\d+)?\b",
        r"\bat that time\b",
        r"\bin the past\b",
        r"\bhistorically\b",
        r"\bwhat did the policy say\b",
    ]

    if any(re.search(pattern, q) for pattern in historical_patterns):
        return "historical"

    return "current"


# ============================================================
# INPUT GUARDRAIL
# ============================================================


@trace("guard")
def guard(s):
    return {"question": check_input(s["question"])}


def extract_reference_date(question: str):
    """
    Extract an explicit historical reference date.

    Supported examples:
        15 March 2024
        March 15, 2024
        March 2024
        2024-03-15

    Month/year references resolve to the last day of that month.
    """

    q = question.lower()

    # ISO date: YYYY-MM-DD
    match = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", q)
    if match:
        try:
            return date(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3)),
            )
        except ValueError:
            return None

    months = (
        "january|february|march|april|may|june|"
        "july|august|september|october|november|december"
    )

    # 15 March 2024
    match = re.search(
        rf"\b(\d{{1,2}})\s+({months})\s+(\d{{4}})\b",
        q,
    )

    if match:
        try:
            return datetime.strptime(
                f"{match.group(1)} {match.group(2)} {match.group(3)}",
                "%d %B %Y",
            ).date()
        except ValueError:
            return None

    # March 15, 2024
    match = re.search(
        rf"\b({months})\s+(\d{{1,2}}),?\s+(\d{{4}})\b",
        q,
    )

    if match:
        try:
            return datetime.strptime(
                f"{match.group(1)} {match.group(2)} {match.group(3)}",
                "%B %d %Y",
            ).date()
        except ValueError:
            return None

    # March 2024: resolve to the end of March.
    match = re.search(rf"\b({months})\s+(\d{{4}})\b", q)

    if match:
        try:
            month_date = datetime.strptime(
                f"{match.group(1)} {match.group(2)}",
                "%B %Y",
            ).date()

            last_day = calendar.monthrange(
                month_date.year,
                month_date.month,
            )[1]

            return date(month_date.year, month_date.month, last_day)
        except ValueError:
            return None

    return None


def filter_versions_as_of(hits, reference_date):
    """
    Keep only the latest available version of each document
    that was effective on or before the requested date.
    """

    eligible = []

    for hit in hits:
        metadata = hit.get("metadata", {})
        effective_value = metadata.get("effective_date")

        if not effective_value:
            continue

        try:
            effective_date = date.fromisoformat(str(effective_value)[:10])
        except (ValueError, TypeError):
            continue

        if effective_date <= reference_date:
            eligible.append((hit, effective_date))

    # Identify the latest eligible version per document.
    latest_dates = {}

    for hit, effective_date in eligible:
        metadata = hit.get("metadata", {})
        document_id = metadata.get("document_id") or metadata.get("doc_id") or hit["id"]

        if (
            document_id not in latest_dates
            or effective_date > latest_dates[document_id]
        ):
            latest_dates[document_id] = effective_date

    # Keep chunks belonging to the selected version.
    return [
        hit
        for hit, effective_date in eligible
        if effective_date
        == latest_dates.get(
            hit.get("metadata", {}).get("document_id")
            or hit.get("metadata", {}).get("doc_id")
            or hit["id"]
        )
    ]


# ============================================================
# DOCUMENT GROUPING
# ============================================================


def group_by_document(hits):
    """
    Group chunks by document ID, version and status.

    This prevents chunks from different policy versions
    sharing the same citation.
    """

    grouped = OrderedDict()

    for hit in hits:
        metadata = hit.get("metadata", {})

        document_id = metadata.get("document_id") or metadata.get("doc_id") or hit["id"]

        version = metadata.get("version", "Unknown")
        status = metadata.get("status", "Unknown")

        group_key = (
            document_id,
            version,
            status,
        )

        if group_key not in grouped:
            grouped[group_key] = {
                "document_id": document_id,
                "title": metadata.get("title", "Document"),
                "version": version,
                "status": status,
                "classification": metadata.get(
                    "classification",
                    "Unknown",
                ),
                "effective_date": metadata.get(
                    "effective_date",
                    "Unknown",
                ),
                "chunks": [],
                "score": hit["score"],
            }

        document = grouped[group_key]

        if len(document["chunks"]) < MAX_CHUNKS_PER_DOCUMENT:
            document["chunks"].append(
                {
                    "text": metadata.get("text", ""),
                    "page": metadata.get("page", 1),
                    "chunk_index": metadata.get("chunk_index"),
                    "score": hit["score"],
                }
            )

    return list(grouped.values())[:MAX_DOCUMENTS]


# ============================================================
# RETRIEVAL
# ============================================================


def plain_text(text):
    """Strip Markdown symbols from a passage for display on source cards."""
    text = re.sub(r"\|(?:[ \t]*:?-{3,}:?[ \t]*\|)+", "", text)  # table dividers
    text = re.sub(r"(?<!\S)#{1,6}[ \t]+|^>[ \t]*|\*\*|`", "", text, flags=re.M)
    text = re.sub(r"\|\s*\|", "; ", text)  # table row breaks
    text = re.sub(r"[ \t]*\|[ \t]*", " · ", text)
    return " ".join(text.split()).strip("·; ")


@trace("retrieve")
def retrieve(s):

    p = s["principal"]
    question = s["question"]

    # Preserve conversation context for follow-up retrieval.
    prior_questions = [
        m["content"] for m in s.get("history", []) if m["role"] == "user"
    ]

    query = (
        prior_questions[-1] + "\nFollow-up: " + question
        if prior_questions
        else question
    )

    # Detect intent using the current question.
    retrieval_mode = detect_retrieval_mode(question)

    # Generate query embedding.
    query_vector = embed_query(query)

    # Pinecone retrieval with existing ACL security.
    hits = search(
        p.tenant,
        query_vector,
        p.groups,
        p.subject,
        limit=CANDIDATE_LIMIT,
    )

    # Apply relevance threshold.
    hits = [hit for hit in hits if hit["score"] >= settings().min_relevance]

    # Current questions must use Active policies only.
    if retrieval_mode == "current":
        hits = [
            hit
            for hit in hits
            if str(hit.get("metadata", {}).get("status", "")).lower() == "active"
        ]

    # Historical and comparison questions retain both statuses.
    elif retrieval_mode in ("historical", "comparison"):
        hits = [
            hit
            for hit in hits
            if str(hit.get("metadata", {}).get("status", "")).lower()
            in ("active", "superseded")
        ]

        # Historical questions with an explicit date must only
        # retrieve policy versions valid on that date.
        if retrieval_mode == "historical":
            reference_date = extract_reference_date(question)

            if reference_date:
                before_count = len(hits)
                hits = filter_versions_as_of(hits, reference_date)

                print(f"[RAG] Historical reference date: {reference_date}")
                print(f"[RAG] Date-filtered chunks: " f"{before_count} -> {len(hits)}")

    print(f"[RAG] Retrieval mode: {retrieval_mode}")
    print(f"[RAG] Candidate chunks after filtering: {len(hits)}")

    # Group chunks without mixing document versions.
    documents = group_by_document(hits)

    # Prepare citation metadata.
    sources = [
        {
            "index": i + 1,
            "document_id": doc["document_id"],
            "title": doc["title"],
            "version": doc["version"],
            "status": doc["status"],
            "classification": doc["classification"],
            "effective_date": doc["effective_date"],
            "pages": sorted(
                {chunk["page"] for chunk in doc["chunks"] if chunk["page"] is not None}
            ),
            "excerpt": "\n\n".join(
                plain_text(chunk["text"])[:320] for chunk in doc["chunks"]
            ),
        }
        for i, doc in enumerate(documents)
    ]

    return {
        "passages": documents,
        "sources": sources,
        "retrieval_mode": retrieval_mode,
    }


# ============================================================
# ROUTING
# ============================================================


def route(s):
    return "generate" if s["passages"] else "no_evidence"


# ============================================================
# NO EVIDENCE RESPONSE
# ============================================================


@trace("no_evidence")
def no_evidence(s):

    return {
        "answer": (
            "I could not find supporting evidence in documents "
            "you are authorized to access."
        ),
        "status": "no_evidence",
    }


# ============================================================
# LLM GENERATION
# ============================================================


@trace("generate")
def generate(s):

    evidence_blocks = []

    for i, doc in enumerate(s["passages"], 1):

        header = (
            f'[{i}] {doc["title"]} '
            f'({doc["document_id"]})\n'
            f'Version: {doc["version"]}\n'
            f'Status: {doc["status"]}\n'
            f'Effective Date: {doc["effective_date"]}\n'
            f'Classification: {doc["classification"]}'
        )

        passages = []

        for chunk in doc["chunks"]:
            passages.append(
                f'Page {chunk["page"]}, '
                f'Chunk {chunk["chunk_index"]}:\n'
                f'{check_evidence(chunk["text"])}'
            )

        evidence_blocks.append(header + "\n" + "\n\n".join(passages))

    evidence = "\n\n---\n\n".join(evidence_blocks)

    result = answer(
        s["question"],
        evidence,
        s.get("history", []),
    )

    return {
        "answer": result["answer"],
        "evidence_status": result["evidence_status"],
        "citations": result["citations"],
        "status": "answered",
    }


# ============================================================
# OUTPUT VALIDATION
# ============================================================


@trace("validate")
def validate(s):

    original_answer = s["answer"]
    validated_answer = check_output(original_answer)

    if validated_answer != original_answer:
        return {
            "answer": validated_answer,
            "citations": [],
            "sources": [],
            "status": "guardrail_blocked",
        }

    citations = s.get("citations", [])
    sources = s.get("sources", [])

    valid_indices = {
        source["index"]
        for source in sources
        if isinstance(source.get("index"), int)
        and not isinstance(source.get("index"), bool)
    }

    cited_indices = set(citations)

    # Reject the entire citation set if any index is invalid.
    invalid_indices = cited_indices - valid_indices

    if invalid_indices:
        return {
            "answer": validated_answer,
            "citations": [],
            "sources": [],
            "status": "unverified",
        }

    filtered_sources = [
        source for source in sources if source["index"] in cited_indices
    ]

    if s.get("evidence_status") == "insufficient_evidence":
        status = "insufficient_evidence"

    elif s.get("evidence_status") == "supported" and cited_indices:
        status = "answered"

    else:
        status = "unverified"

    return {
        "answer": validated_answer,
        "citations": sorted(cited_indices),
        "sources": filtered_sources,
        "status": status,
    }


# ============================================================
# LANGGRAPH CONSTRUCTION
# ============================================================


def make_graph():

    g = StateGraph(State)

    for name, fn in [
        ("guard", guard),
        ("retrieve", retrieve),
        ("no_evidence", no_evidence),
        ("generate", generate),
        ("validate", validate),
    ]:
        g.add_node(name, fn)

    g.add_edge(START, "guard")
    g.add_edge("guard", "retrieve")

    g.add_conditional_edges(
        "retrieve",
        route,
        {
            "generate": "generate",
            "no_evidence": "no_evidence",
        },
    )

    g.add_edge("generate", "validate")
    g.add_edge("validate", END)
    g.add_edge("no_evidence", END)

    return g.compile()


graph = make_graph()


# ============================================================
# PUBLIC CHAT INTERFACE
# ============================================================


@trace("chat")
def chat(p, question, history=None):

    r = graph.invoke(
        {
            "principal": p,
            "question": question,
            "history": history or [],
        }
    )

    return {
        "answer": r["answer"],
        "citations": r.get("citations", []),
        "sources": r.get("sources", []),
        "status": r.get("status", "answered"),
    }
