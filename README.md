# Enterprise RAG Platform

### A Security-Aware Retrieval-Augmented Generation System with Document-Level Access Control and Human-in-the-Loop Workflows

[![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![AWS S3](https://img.shields.io/badge/AWS-S3-569A31?logo=amazons3&logoColor=white)](https://aws.amazon.com/s3/)
[![Pinecone](https://img.shields.io/badge/Vector_DB-Pinecone-000000)](https://www.pinecone.io/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/Tests-41_Passed-success)](#testing-and-quality)

---

## Overview

Enterprise RAG is a full-stack Retrieval-Augmented Generation (RAG) platform designed to make organizational knowledge searchable through natural-language conversations while maintaining document-level access restrictions and traceable operations.

Unlike a basic document chatbot, the system focuses on the engineering challenges involved in enterprise knowledge systems:

- Processing and indexing organizational documents.
- Retrieving relevant information from a vector database.
- Enforcing tenant and document-level access restrictions.
- Generating evidence-grounded answers with source references.
- Abstaining when retrieved evidence is insufficient.
- Detecting sensitive requests and applying deterministic guardrails.
- Requiring administrator approval before supported sensitive actions are executed.
- Maintaining an audit trail for important system operations.

The objective is to combine the flexibility of LLM-powered question answering with the controls expected from enterprise software.

## Key Features

### 1. Document Ingestion Pipeline

A document ingestion workflow handles document uploads and indexing.

- Secure upload initialization through backend-generated S3 presigned URLs.
- Document metadata and lifecycle tracking in PostgreSQL.
- Document processing and text extraction.
- Chunk generation and embedding creation.
- Vector indexing in Pinecone.
- Document status management, including processing and ready states.
- Version-aware document metadata.

The upload workflow separates file storage from application metadata, avoiding the need to transfer large files directly through the API server.

### 2. Retrieval-Augmented Generation

The platform uses a retrieval-based architecture to ground LLM responses in indexed organizational knowledge.

**Retrieval workflow:**

1. Receive a natural-language question.
2. Identify documents accessible to the requesting principal.
3. Retrieve relevant document chunks from the vector database.
4. Construct a context-grounded prompt.
5. Generate a response using the configured language model.
6. Return the answer with supporting source references.

The system prioritizes evidence-backed responses rather than generating answers from unsupported assumptions.

**Important behavior:** When the available evidence is insufficient, the system can abstain instead of presenting an unsupported answer as fact.

### 3. Multi-Tenant and Document-Level Access Control

Access control is incorporated into document retrieval and application workflows.

The platform maintains:

- Tenant identifiers.
- Document ownership metadata.
- Allowed-group metadata.
- Document version information.
- Requester identity and group context.

Document visibility is restricted using tenant, ownership, and group-based checks.

This helps prevent users from retrieving documents outside their authorized scope.

### 4. Human-in-the-Loop Approval Workflow

The platform includes a human-in-the-loop (HITL) workflow for supported sensitive operations.

Instead of automatically executing every requested action, the system can route eligible requests through administrator review.

**Workflow:**

```text
User Request
     |
     v
Request Classification
     |
     v
Approval Required?
     |
     +------ No ------> Normal RAG Response
     |
     v
Create Approval Request
     |
     v
Pending Administrator Review
     |
     +------ Reject ------> Mark Rejected
     |
     v
Administrator Approves
     |
     v
Validate Request and Document
     |
     v
Execute Supported Action
     |
     v
Record Execution Result
     |
     v
Requester Checks Status
     |
     v
Authorized Download
```

The current supported export workflow includes:

- Pending approval creation.
- Administrator approval and rejection.
- Tenant and requester validation.
- Document ownership and group-access verification.
- Document readiness and version validation.
- S3 object existence verification.
- Atomic execution claiming to prevent duplicate execution.
- Execution status and error tracking.
- Fresh, short-lived download URL generation after authorization checks.

The download URL is generated only when the requester checks a successfully completed export. It is not stored as a permanent database credential.

Unsupported actions are explicitly marked as non-executable rather than being silently executed.

### 5. Security and Guardrails

Security is treated as part of the application workflow rather than an afterthought.

Implemented controls include:

- Tenant-scoped database queries.
- Document-level ownership and group checks.
- Administrator-only approval decisions.
- Requester-scoped approval status access.
- Document version validation.
- S3 object verification before export.
- Duplicate-execution protection.
- Sensitive-input and sensitive-output guardrail handling.
- Audit events for important operations.
- Short-lived S3 presigned download URLs.

The guardrail monitoring endpoint also exposes recorded sensitive-input and sensitive-output events.

### 6. Auditability and Operational Visibility

Important operations are recorded to support traceability.

Examples include:

- Document-related operations.
- Approval requests.
- Administrator decisions.
- Export execution outcomes.
- Guardrail events.

Approval state and execution state are tracked separately, making it possible to distinguish an approved request from an action that actually completed.

---

## Architecture

```text
                  ┌──────────────────────────┐
                  │       Web Interface     │
                  │   HTML / CSS / JavaScript│
                  └────────────┬─────────────┘
                               │
                               ▼
                  ┌──────────────────────────┐
                  │       FastAPI API        │
                  │                          │
                  │  Authentication Context  │
                  │  Tenant / ACL Validation │
                  │  Document Management     │
                  │  Chat & Approval Routes  │
                  └────────────┬─────────────┘
                               │
             ┌─────────────────┼──────────────────┐
             │                 │                  │
             ▼                 ▼                  ▼
    ┌────────────────┐ ┌───────────────┐ ┌──────────────────┐
    │   PostgreSQL   │ │   AWS S3      │ │    RAG Engine    │
    │                │ │               │ │                  │
    │ Documents      │ │ Original      │ │ Text Processing  │
    │ Tenants        │ │ Documents     │ │ Chunking         │
    │ Approvals      │ │               │ │ Embeddings       │
    │ Audit Events   │ │ Presigned     │ │ Retrieval        │
    │ Execution Data │ │ URLs          │ │ Answer Generation│
    └────────────────┘ └───────────────┘ └────────┬─────────┘
                                                  │
                                                  ▼
                                       ┌────────────────────┐
                                       │     Pinecone       │
                                       │                    │
                                       │ Vector Index       │
                                       │ Tenant Namespaces  │
                                       │ Similarity Search  │
                                       └────────────────────┘
```

### Core Components

| Component | Responsibility |
|---|---|
| FastAPI | API endpoints and application orchestration |
| PostgreSQL | Documents, tenant metadata, approvals, and audit records |
| AWS S3 | Original document storage |
| Pinecone | Vector storage and semantic retrieval |
| FastEmbed | Local embedding generation |
| LLM integration | Context-grounded answer generation |
| HTML / CSS / JavaScript | Web application interface |
| Docker | Containerized application deployment |
| Pytest | Automated testing |
| Ruff | Python linting and code quality |

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL |
| Database Driver | Psycopg |
| Object Storage | AWS S3 |
| Vector Database | Pinecone |
| Embeddings | FastEmbed, BAAI/bge-small-en-v1.5 |
| Embedding Dimension | 384 |
| Cloud Infrastructure | AWS |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |
| Code Quality | Ruff |
| CI/CD | GitHub Actions |

---

## Project Structure

```text
Enterprise-RAG/
│
├── app/
│   ├── main.py
│   ├── approval_actions.py
│   │
│   ├── static/
│   │   ├── css/
│   │   │   └── styles.css
│   │   └── js/
│   │       └── app.js
│   │
│   └── templates/
│       └── index.html
│
├── worker/
│
├── infra/
│   ├── schema.sql
│   └── migrations/
│       ├── 001_approval_execution.sql
│       └── 002_disable_legacy_execution.sql
│
├── tests/
│   ├── test_approval_actions.py
│   └── test_approval_api.py
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
└── README.md
```

*The tree highlights the main application and infrastructure components; additional modules and test files may exist in the repository.*

---

## Getting Started

### Prerequisites

Install the following before running the application:

- Python 3.13
- Git
- Docker Desktop
- AWS account with appropriate S3 permissions
- PostgreSQL database
- Pinecone account and index

### 1. Clone the Repository

```bash
git clone https://github.com/atul-vish/Enterprise-RAG.git

cd Enterprise-RAG
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt

pip install -r requirements-dev.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

Use `.env.example` as the configuration reference.

The application requires configuration for the services it uses, including:

| Configuration | Purpose |
|---|---|
| Database connection | PostgreSQL connectivity |
| AWS credentials | S3 operations |
| AWS region | AWS service region |
| S3 bucket | Document storage |
| Pinecone API key | Vector database access |
| Pinecone index | Vector index configuration |
| LLM configuration | Language model access |

Use the exact variable names defined in the project's configuration module and `.env.example`.

**Security:** Never commit `.env`, cloud credentials, API keys, or presigned URLs to GitHub.

### 5. Initialize the Database

Apply the base database schema:

```text
infra/schema.sql
```

For an existing database, apply migrations in order:

```text
infra/migrations/001_approval_execution.sql
infra/migrations/002_disable_legacy_execution.sql
```

**Migration warning:** Migration `002_disable_legacy_execution.sql` is a one-time historical-data migration. It disables legacy approval records and must not be rerun against a database containing new approval requests.

### 6. Run the Application

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Run with Docker

Build the application image:

```bash
docker build -t enterprise-rag:latest .
```

Run using Docker Compose:

```bash
docker compose up --build -d
```

Check container status:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f enterprise-rag
```

Stop the application:

```bash
docker compose down
```

---

## API Overview

The application exposes REST endpoints for document management, conversational retrieval, approvals, and operational monitoring.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/documents/uploads` | Initialize a document upload |
| POST | `/api/documents/complete` | Complete upload and trigger ingestion |
| GET | `/api/documents` | Retrieve accessible documents |
| POST | `/api/chat` | Submit a question to the RAG system |
| GET | `/api/approvals` | Retrieve approval information |
| POST | `/api/approvals/{approval_id}/decision` | Approve or reject a request |
| GET | `/api/approvals/{approval_id}` | Check requester approval and execution status |
| GET | `/api/admin/guardrails` | Retrieve guardrail event metrics |

Interactive API documentation is available at `/docs` when the application is running.

---

## Testing and Quality

The project includes automated tests for application behavior, approval workflows, and execution safeguards.

Run the test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q
```

Run Ruff:

```powershell
.\.venv\Scripts\ruff.exe check app/ worker/ tests/
```

Check installed dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip check
```

Validate frontend JavaScript:

```powershell
node --check app/static/js/app.js
```

### Latest Validation Results

| Check | Result |
|---|---|
| Automated tests | 41 passed |
| Ruff | Passed |
| Dependency consistency | Passed |
| JavaScript syntax validation | Passed |
| Docker image build | Local verification pending Docker Engine availability |

### Continuous Integration

GitHub Actions is configured to run:

1. Repository checkout.
2. Python environment setup.
3. Dependency installation.
4. Dependency consistency checks.
5. Automated tests.
6. Ruff linting.
7. Docker Buildx setup.
8. Docker image build.

This provides automated validation of application changes before they are considered ready for integration.

---

## Engineering Decisions

Some of the important engineering decisions behind this project include:

**Evidence-grounded generation**

The system prioritizes retrieved document evidence and avoids presenting unsupported information as a verified answer.

**Separation of storage responsibilities**

PostgreSQL stores application metadata, S3 stores original documents, and Pinecone handles vector retrieval.

**Authorization before retrieval and execution**

Access checks are applied to document visibility and sensitive operations instead of relying only on frontend restrictions.

**Human approval for sensitive operations**

Sensitive supported actions require explicit administrator review before execution.

**Short-lived download access**

Download URLs are generated after authorization and document validation, with a limited validity period.

**Testable execution logic**

Approval and export logic is separated into dedicated application modules with automated tests.

---

## Current Limitations

This repository is an engineering project and demonstration platform. It should not be interpreted as a fully production-hardened enterprise deployment.

Current limitations include:

- The demonstration principal/authentication context is hardcoded and must be replaced with a production identity provider.
- Production-grade identity federation, credential management, and tenant isolation require additional deployment work.
- The configured AWS, PostgreSQL, and Pinecone services must be provisioned separately.
- Production monitoring, distributed tracing, rate limiting, and operational alerting require further integration.
- Deployment security, backup policies, disaster recovery, and load testing need environment-specific validation.

The application should be reviewed and hardened before handling real confidential organizational data.

---

## Future Improvements

Potential areas for further development:

- Production identity integration using OAuth2/OIDC.
- Fine-grained role-based and attribute-based access control.
- Hybrid retrieval combining semantic and keyword search.
- Reranking for improved retrieval relevance.
- Retrieval and generation evaluation pipelines.
- Advanced observability and performance monitoring.
- Distributed ingestion workers and asynchronous processing.
- Automated document lifecycle management.
- Comprehensive load and security testing.

---

## Author

**Atul Vishwakarma**

AI/ML Engineer | Generative AI | RAG Systems | Backend Engineering

- GitHub: [@atul-vish](https://github.com/atul-vish)
- Developer Profile: [Google Developer Profile](https://g.dev/atul2005)

---

## License

Add an appropriate open-source license before distributing or reusing this project. Until a license is included in the repository, all rights remain with the copyright holder.
