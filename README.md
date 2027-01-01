<div align="center">

# Enterprise RAG

**Version-aware, permission-filtered question answering over company policy documents, with guardrails and human approval for exports.**

<img src="assets/enterprise-rag-thumbnail.png" alt="Enterprise RAG interface preview" width="100%"/>

[**Live demo**](https://enterprise-rag-delta-seven.vercel.app) · [**Demo video**](assets/Demo-video.mp4) · [**Quick start**](#quick-start) · [**Architecture**](#architecture)

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C)
![Pinecone](https://img.shields.io/badge/Pinecone-000000)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue)](LICENSE)

</div>

---

## Why this project

A basic "chat with your PDF" app retrieves similar text and hopes the model behaves. Company policy questions need more than that:

| Problem | How it is handled here |
|---|---|
| Old and new policy versions contradict each other | The question is classified as current, historical or comparison, and retrieval is filtered to match |
| Not everyone may read every document | An access filter is applied **inside** the vector query, so restricted chunks never reach the model |
| Models fill gaps with plausible guesses | Structured output with an explicit `insufficient_evidence` state, plus citation validation |
| Documents and users can carry prompt injection | Input, evidence and output guardrails |
| Some requests should not run automatically | Export requests wait for an approver, then execute at most once |

## Features

- **LangGraph pipeline:** `guard → retrieve → generate → validate`, with a separate no-evidence path that skips the LLM.
- **Version-aware retrieval:** "As of 15 March 2024, how many office days were required?" resolves to the version in force on that date.
- **Citations you can check:** each source carries document ID, version, status, classification, effective date, pages and an excerpt.
- **Role-based access:** guest, employee and executive roles, enforced by FastAPI dependencies rather than by hiding buttons.
- **Signed sessions:** HMAC-signed, HTTP-only cookies, constant-time credential checks and failed-login throttling.
- **Human-in-the-loop export:** approval, atomic execution claim, storage verification and a 5-minute presigned download URL.
- **Conversation memory:** the last 6 turns, stored in PostgreSQL and private to their owner.
- **Audit trail:** logins, uploads, approvals, exports and blocked requests.
- **Privacy-preserving tracing:** optional Rius telemetry that never captures prompts or answers.

## Architecture

```mermaid
flowchart LR
    UI["Web UI<br/>HTML · CSS · JS"] --> API["FastAPI<br/>sessions · RBAC · guardrails"]
    API --> G["LangGraph<br/>RAG pipeline"]
    API --> PG[("PostgreSQL<br/>documents · approvals<br/>chat · audit")]
    API --> S3[("AWS S3<br/>original files")]
    G --> E["FastEmbed<br/>bge-small-en-v1.5"]
    G --> V[("Pinecone<br/>per-tenant namespace")]
    G --> L["Groq<br/>gpt-oss-120b"]
```

The hosted setup serves the static frontend from **Vercel**, which proxies `/api/*` to the FastAPI service on **Render**.

### Query pipeline

```mermaid
flowchart LR
    Q([Question]) --> A[Input guardrail]
    A --> R["Retrieve<br/>ACL · relevance · version filters"]
    R -->|no passages| N[Abstain]
    R -->|passages| M["Generate<br/>strict JSON schema"]
    M --> V["Validate<br/>secrets · citations"]
    V --> O([Answer + sources])
```

| Setting | Value |
|---|---|
| Embeddings | `BAAI/bge-small-en-v1.5`, 384 dimensions, run locally on CPU |
| Similarity | Cosine |
| Chunking | 1,200 characters with 180 overlap |
| Candidates | Top 10, minimum score 0.25 |
| Context sent to the LLM | Up to 5 documents, 2 chunks each |
| Generation | Temperature 0.1, strict JSON schema |

### Design decisions

- **Filter at retrieval, not after generation.** A document the model never sees cannot be leaked by it.
- **Group evidence by document, version and status.** Two versions of a policy never share a citation.
- **Rules for version intent.** Regex routing is predictable and testable. The trade-off is that unusual phrasing falls back to current policy.
- **Fail closed on citations.** One invalid citation index discards the whole source list and marks the answer `unverified`.
- **Keep approval and execution state separate.** "Approved" does not mean "succeeded".

## Security model

| Role | Chat | Feedback | Request export | Manage documents | Approve and view metrics |
|---|:-:|:-:|:-:|:-:|:-:|
| Guest | ✅ | ✅ | — | — | — |
| Employee | ✅ | ✅ | ✅ | — | — |
| Executive | ✅ | ✅ | ✅ | ✅ | ✅ |

- **Input:** normalizes zero-width characters, spaced letters and leetspeak before matching injection, secret-extraction and jailbreak patterns.
- **Evidence:** passages are marked as untrusted, and lines imitating prompt sections are defused.
- **Output:** answers containing keys, tokens, private keys or connection strings are blocked.
- **Actions:** only an explicit "export the handbook" request is executable. Every other action type is recorded as non-executable.

These guardrails are pattern-based. They reduce risk but do not guarantee protection against prompt injection.

## Quick start

**You need:** Python 3.13, a PostgreSQL database, a [Pinecone](https://www.pinecone.io/) API key, a [Groq](https://console.groq.com/) API key and an AWS S3 bucket.

### 1. Install

```bash
git clone https://github.com/atul-vish/Enterprise-RAG.git
cd Enterprise-RAG
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure

Create a `.env` file in the project root:

```env
# LLM
GROQ_API_KEY=

# Vector database
PINECONE_API_KEY=
PINECONE_INDEX_NAME=enterprise-rag
PINECONE_CLOUD=aws
PINECONE_REGION=us-east-1
# Required: must match the embedding model
EMBED_DIM=384

# Database and storage
DATABASE_URL=
AWS_REGION=
S3_BUCKET=
# Leave both keys empty to use the default AWS credential chain
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=

# Login (SESSION_SECRET: a long random string)
SESSION_SECRET=
EMPLOYEE_ID=
EMPLOYEE_PASSWORD=
EXECUTIVE_ID=
EXECUTIVE_PASSWORD=
# Use workspace,guest to let guests search the sample corpus
GUEST_GROUPS=guest
```

Optional: `GROQ_MODEL`, `MIN_RELEVANCE`, `MEMORY_TURNS`, `HITL_ENABLED`, `MAX_UPLOAD_BYTES`, `RIUS_API_KEY`.

### 3. Initialize and load the sample data

```bash
python scripts/init_db.py
python -m worker.ingest_local            # dry run: shows what would be indexed
python -m worker.ingest_local --upload   # embed and index into Pinecone
```

### 4. Run

```bash
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. API docs are at <http://127.0.0.1:8000/api/docs>.

### Docker

```bash
docker compose up --build -d
docker compose logs -f enterprise-rag
```

The image contains the application only. Run the database and sample-data steps from your host.

## Sample corpus

[`Dummy Dataset/`](<Dummy Dataset/README.md>) contains 12 fictional policies for "Meridian Axis Technologies" (10 current, 2 superseded). It is built to stress version conflicts, multi-document answers, restricted documents, unanswerable questions and stale metadata.

Try these:

- *How many days of Privilege Leave does an employee in India get each year?*
- *As of 15 March 2024, how many office days per week were required?*
- *How did the work-from-anywhere allowance change in the revised hybrid policy?*

Two confidential documents are indexed for roles that no demo login holds by default, so they are not retrievable in the demo.

The corpus includes a [28-question evaluation set](<Dummy Dataset/evaluation/eval_questions.json>). An automated scoring harness is not yet included, so no accuracy figures are claimed here.

## API

| Method | Endpoint | Access |
|---|---|---|
| `POST` | `/api/auth/login`, `/api/auth/guest` | Public |
| `POST` | `/api/chat` | All roles |
| `GET` | `/api/conversations/{id}/messages` | Owner |
| `POST` | `/api/feedback` | All roles |
| `GET` | `/api/approvals/mine`, `/api/approvals/{id}` | Requester |
| `GET` | `/api/documents` | Executive |
| `POST` | `/api/documents/uploads`, `/api/documents/complete` | Executive |
| `GET` | `/api/approvals` | Executive |
| `POST` | `/api/approvals/{id}/decision` | Executive |
| `GET` | `/api/admin/metrics`, `/api/admin/guardrails` | Executive |
| `GET` | `/health/live`, `/health/ready` | Public |

## Project structure

```text
app/
├── main.py              # API routes
├── graph.py             # LangGraph RAG pipeline
├── guardrails.py        # input, evidence and output checks
├── vector.py            # Pinecone index and ACL-filtered search
├── embeddings.py        # FastEmbed wrapper
├── llm.py               # Groq structured generation
├── approval_actions.py  # export classification and execution
├── auth/                # roles, sessions, permissions
└── static/, templates/  # web UI
worker/                  # upload ingestion and sample-corpus loader
infra/schema.sql         # database schema
tests/                   # pytest suite
Dummy Dataset/           # sample policies and evaluation questions
```

## Development

```bash
pip install pytest ruff
pytest tests/ -q
ruff check app/ worker/ tests/
```

GitHub Actions is configured to run dependency checks, tests, linting and a Docker build on pushes and pull requests.

## Limitations

This is a reference implementation, not a production deployment.

- **Documents and metrics pages are still simulated.** Sign-in, chat and approvals use the backend; use the API to upload documents or read metrics.
- **Uploads are always treated as current.** They have no effective date or supersede chain, so they are left out of questions about a specific past date.
- **Demo identity.** One shared login per role and a single workspace. There is no identity provider.
- **Synchronous ingestion**, with no OCR for scanned PDFs.
- **In-memory login throttling**, per process, and no rate limit on chat.
- **No automated RAG evaluation**, load testing or penetration testing yet.

## Roadmap

- [ ] Connect the documents and metrics pages to their APIs
- [ ] Effective dates and version replacement for uploaded documents
- [ ] Evaluation harness for retrieval, citation accuracy, abstention and access leakage
- [ ] Hybrid (keyword + semantic) retrieval and cross-encoder reranking
- [ ] OIDC single sign-on with per-user groups
- [ ] Queue-based asynchronous ingestion with OCR

## Author

**Atul Vishwakarma**, AI/ML Engineer
[GitHub](https://github.com/atul-vish) · [Google Developer Profile](https://g.dev/atul2005)

## License

Licensed under the [Apache License 2.0](LICENSE).
