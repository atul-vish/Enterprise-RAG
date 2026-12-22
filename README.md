<!-- ================================================== -->
<!-- PROJECT BANNER / THUMBNAIL -->
<!-- ================================================== -->

<div align="center">

# Enterprise RAG Platform

### Secure, Evidence-Grounded AI Knowledge Assistant with Multi-Tenant Access Control & Human-in-the-Loop Workflows

<img src="assets/enterprise-rag-thumbnail.png" alt="Enterprise RAG Platform - Project Thumbnail" width="100%"/>

<br/>

[![Live Demo](https://img.shields.io/badge/Live_Demo-Visit_Project-00C853?style=for-the-badge&logo=vercel&logoColor=white)](https://enterprise-rag-delta-seven.vercel.app)
[![GitHub](https://img.shields.io/badge/GitHub-Source_Code-181717?style=for-the-badge&logo=github)](https://github.com/atul-vish/Enterprise-RAG)

<br/>

[![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Pinecone](https://img.shields.io/badge/Vector_DB-Pinecone-000000)](https://www.pinecone.io/)
[![AWS](https://img.shields.io/badge/Cloud-AWS-FF9900?logo=amazonaws&logoColor=white)](https://aws.amazon.com/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/Tests-41_Passed-success)](#testing-and-code-quality)

</div>

---

## Overview

**Enterprise RAG** is a full-stack, security-aware Retrieval-Augmented Generation (RAG) platform designed to transform organizational documents into an intelligent, conversational knowledge system.

Unlike conventional PDF chatbots and basic RAG implementations, this project focuses on the engineering challenges of building enterprise-oriented AI applications.

It combines LLM-powered question answering, semantic vector retrieval, document-level authorization, multi-tenant data isolation, deterministic security guardrails, and Human-in-the-Loop (HITL) approval workflows.

The system ensures that users can retrieve information only from documents within their authorized scope, receive evidence-grounded answers, and request sensitive operations through controlled approval workflows.

### Core Objectives

- Build an end-to-end document ingestion and retrieval pipeline.
- Generate context-aware answers grounded in organizational knowledge.
- Enforce tenant-level and document-level access restrictions.
- Prevent unsupported answers through evidence-based retrieval and abstention.
- Introduce Human-in-the-Loop approval for sensitive operations.
- Maintain traceable records of approvals, executions, and security events.
- Design modular backend infrastructure suitable for further production hardening.

---

## Key Features

### 1. Intelligent Document Ingestion Pipeline

A complete document processing workflow that transforms uploaded organizational documents into searchable knowledge.

**Capabilities:**

- Secure document upload initialization using AWS S3 presigned URLs.
- Document metadata and lifecycle management through PostgreSQL.
- Automated document text extraction and processing.
- Intelligent text chunking.
- Embedding generation using FastEmbed.
- Vector indexing and storage in Pinecone.
- Document processing and readiness status tracking.
- Version-aware document metadata management.

**Engineering highlight:** Separates original document storage, application metadata, and vector representations instead of storing everything in a single system.

### 2. Evidence-Grounded Retrieval-Augmented Generation

An end-to-end RAG pipeline that retrieves relevant organizational information before generating responses.

**Retrieval workflow:**

1. Receive a natural-language query.
2. Identify the requesting user's authorized document scope.
3. Retrieve relevant chunks from Pinecone.
4. Construct a context-grounded prompt.
5. Generate an answer using the configured LLM.
6. Return the response with supporting document references.

**Key capabilities:**

- Semantic vector search.
- Context-aware answer generation.
- Source-backed responses.
- Document and version-aware references.
- Evidence sufficiency checks.
- Abstention when supporting information is unavailable.

**Engineering highlight:** The system prioritizes verifiable document evidence instead of allowing the LLM to present unsupported assumptions as organizational facts.

### 3. Multi-Tenant Architecture & Document-Level Access Control

Security is integrated into the application's retrieval and authorization workflows.

The platform maintains:

- Tenant identifiers.
- Document ownership metadata.
- Allowed-group metadata.
- Document version information.
- Requester identity and group context.

**Access-control capabilities:**

- Tenant-scoped database queries.
- Document ownership validation.
- Group-based document visibility.
- Requester-specific authorization checks.
- Restricted document retrieval.
- Protected application operations.

This architecture helps prevent unauthorized users from accessing documents outside their permitted organizational scope.

### 4. Role-Based Access & Protected Workflows

The application separates ordinary document interactions from privileged administrative operations.

Protected operations use permission-based authorization rather than relying exclusively on frontend visibility.

The permission model covers:

- Document management.
- Document reading.
- Conversational access.
- Feedback submission.
- Metrics access.
- Approval review and decisions.
- Requester-specific approval access.
- Guardrail monitoring.

**Engineering highlight:** Authorization is enforced at the backend, ensuring that hiding a frontend button is never treated as a security boundary.

### 5. Human-in-the-Loop (HITL) Approval System

One of the most important features of this project is its Human-in-the-Loop architecture.

Instead of automatically executing every sensitive request, the system routes supported operations through an administrator approval process.

**Approval lifecycle:**

```text
       User Request
            |
            v
    Request Classification
            |
            v
      Approval Required?
            |
       +----+----+
       |         |
      No        Yes
       |         |
       v         v
   Normal RAG  Create Approval
    Response     Request
                   |
                   v
             Pending Review
                   |
                   v
           Administrator Review
                   |
             +-----+-----+
             |           |
           Reject      Approve
             |           |
             v           v
          Rejected   Validate Request
                         |
                         v
                  Execute Supported
                       Action
                         |
                         v
                  Record Execution
                         |
                         v
                  Authorized Access
```

**Implemented capabilities:**

- Approval request creation.
- Administrator approval and rejection.
- Tenant and requester validation.
- Document ownership and group-access verification.
- Document readiness and version validation.
- S3 object existence verification.
- Atomic execution claiming to prevent duplicate execution.
- Execution status and error tracking.
- Short-lived, authorized download URL generation.

**Secure export mechanism:**

The currently supported sensitive operation is controlled document export.

Download URLs are generated only after successful execution and authorization checks. They are short-lived and are not stored as permanent database credentials.

Unsupported actions are explicitly marked as non-executable.

### 6. Security Guardrails

Security controls are implemented across document retrieval, application operations, and sensitive workflows.

**Implemented controls:**

- Tenant-scoped database access.
- Document-level authorization.
- Permission-based administrative access.
- Requester-scoped approval visibility.
- Document version validation.
- S3 object verification.
- Duplicate-execution prevention.
- Sensitive-input and sensitive-output guardrail handling.
- Protected approval decisions.
- Short-lived S3 presigned download URLs.

The platform also exposes guardrail monitoring information for recorded sensitive-input and sensitive-output events.

### 7. Auditability & Operational Visibility

Important application operations are recorded to support traceability and operational review.

Tracked events include:

- Document-related operations.
- Approval requests.
- Administrator decisions.
- Export execution outcomes.
- Guardrail events.

Approval status and execution status are maintained separately.

This distinction ensures that an approved operation is not automatically treated as a successfully completed operation.

---

## System Architecture

The application follows a modular architecture that separates the frontend, API layer, application database, object storage, and vector retrieval infrastructure.

```text
                  ┌─────────────────────────┐
                  │      Web Interface      │
                  │   HTML / CSS / JS       │
                  └────────────┬────────────┘
                               |
                               v
                  ┌─────────────────────────┐
                  │       FastAPI           │
                  │                         │
                  │  Authentication Context│
                  │  Authorization / ACL    │
                  │  Document Management    │
                  │  RAG Orchestration       │
                  │  Approval Workflows     │
                  └────────────┬────────────┘
                               |
             ┌─────────────────┼─────────────────┐
             |                 |                 |
             v                 v                 v
      ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
      │  PostgreSQL  │  │    AWS S3    │  │   RAG Engine │
      │              │  │              │  │              │
      │ Documents    │  │ Original     │  │ Text Extract │
      │ Tenants      │  │ Documents    │  │ Chunking     │
      │ Approvals    │  │              │  │ Embeddings   │
      │ Audit Events │  │ Presigned    │  │ Retrieval    │
      │ Execution    │  │ URLs         │  │ Generation   │
      └──────────────┘  └──────────────┘  └──────┬───────┘
                                                 |
                                                 v
                                      ┌──────────────────┐
                                      │     Pinecone     │
                                      │                  │
                                      │ Vector Index     │
                                      │ Tenant Namespace │
                                      │ Semantic Search  │
                                      └──────────────────┘
```

### Architecture Responsibilities

| Component | Responsibility |
|---|---|
| FastAPI | Backend API and application orchestration |
| PostgreSQL | Application metadata, approvals, and audit records |
| AWS S3 | Original document storage |
| Pinecone | Vector storage and semantic retrieval |
| FastEmbed | Local embedding generation |
| LLM Integration | Context-grounded answer generation |
| HTML / CSS / JavaScript | Frontend interface |
| Docker | Application containerization |
| Pytest | Automated testing |
| Ruff | Code quality and linting |

---

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.13 |
| Backend Framework | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL |
| Database Driver | Psycopg |
| Object Storage | AWS S3 |
| Vector Database | Pinecone |
| Embedding Framework | FastEmbed |
| Embedding Model | BAAI/bge-small-en-v1.5 |
| Embedding Dimension | 384 |
| LLM Integration | Configured language model |
| Cloud Infrastructure | AWS |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |
| Code Quality | Ruff |
| CI/CD | GitHub Actions |
| Version Control | Git, GitHub |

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

*This tree highlights the primary application, infrastructure, and testing components.*

---

## Getting Started

Follow these steps to run Enterprise RAG locally.

### Prerequisites

Make sure you have:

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

Use `.env.example` as your configuration reference.

Configure the required services:

| Configuration | Purpose |
|---|---|
| Database connection | PostgreSQL connectivity |
| AWS credentials | S3 operations |
| AWS region | AWS service configuration |
| S3 bucket | Document storage |
| Pinecone API key | Vector database access |
| Pinecone index | Vector index configuration |
| LLM configuration | Language model access |

Use the exact environment variable names defined in the project configuration.

**Important:** Never commit API keys, cloud credentials, `.env` files, or presigned URLs to GitHub.

### 5. Initialize the Database

Apply the base schema:

```text
infra/schema.sql
```

For an existing database, apply migrations in order:

```text
infra/migrations/001_approval_execution.sql

infra/migrations/002_disable_legacy_execution.sql
```

**Migration warning:** Migration `002_disable_legacy_execution.sql` is a one-time historical-data migration. It disables legacy approval records and must not be rerun against a database containing new approval requests.

### 6. Start the Application

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open the application:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Run Using Docker

Build the Docker image:

```bash
docker build -t enterprise-rag:latest .
```

Start the application:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs -f enterprise-rag
```

Stop the application:

```bash
docker compose down
```

---

## API Endpoints

The platform exposes REST APIs for document management, RAG conversations, approval workflows, and operational monitoring.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/documents/uploads` | Initialize document upload |
| POST | `/api/documents/complete` | Complete upload and trigger ingestion |
| GET | `/api/documents` | Retrieve accessible documents |
| POST | `/api/chat` | Submit a question to the RAG engine |
| GET | `/api/approvals` | Retrieve approval information |
| POST | `/api/approvals/{approval_id}/decision` | Approve or reject a request |
| GET | `/api/approvals/{approval_id}` | Check approval and execution status |
| GET | `/api/admin/guardrails` | Retrieve guardrail event information |

Full interactive documentation is available at `/docs`.

---

## Testing and Code Quality

Reliability and maintainability are important parts of the project.

The repository includes automated tests for application behavior, approval workflows, and execution safeguards.

### Run Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q
```

### Run Ruff

```powershell
.\.venv\Scripts\ruff.exe check app/ worker/ tests/
```

### Check Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip check
```

### Validate Frontend JavaScript

```powershell
node --check app/static/js/app.js
```

### Latest Validation Results

| Validation | Result |
|---|---|
| Automated Tests | 41 Passed |
| Ruff Linting | Passed |
| Dependency Consistency | Passed |
| JavaScript Syntax | Passed |
| CI/CD Configuration | GitHub Actions Configured |

### Continuous Integration

GitHub Actions automates the following checks:

1. Repository checkout.
2. Python environment setup.
3. Dependency installation.
4. Dependency consistency validation.
5. Automated test execution.
6. Ruff linting.
7. Docker Buildx setup.
8. Docker image build.

This helps maintain code quality and detect regressions during development.

---

## Key Engineering Decisions

Several engineering decisions shaped the architecture of this project.

| Engineering Decision | Why It Matters |
|---|---|
| Evidence-grounded generation | Reduces unsupported LLM responses |
| Separate storage responsibilities | Keeps metadata, original documents, and vectors independently managed |
| Authorization before retrieval | Prevents unauthorized document access |
| Permission-based backend controls | Enforces access restrictions beyond frontend visibility |
| Human approval for sensitive actions | Keeps privileged operations under human supervision |
| Short-lived download URLs | Reduces exposure of document access credentials |
| Separate approval and execution states | Improves workflow reliability and traceability |
| Dedicated execution modules | Makes sensitive workflows easier to test and maintain |

---

## Current Limitations

This repository represents an engineering project and demonstration platform. It should not be considered a fully production-hardened enterprise deployment.

Current limitations include:

- Demonstration authentication context is hardcoded and should be replaced with a production identity provider.
- Production-grade identity federation and credential management require additional implementation.
- AWS, PostgreSQL, and Pinecone services must be provisioned separately.
- Production monitoring, distributed tracing, rate limiting, and alerting require further integration.
- Deployment security, backup policies, disaster recovery, and load testing require environment-specific validation.

The platform should undergo additional security and operational hardening before processing real confidential organizational data.

---

## Future Improvements

Planned areas for further engineering development:

- OAuth2 / OpenID Connect authentication.
- Advanced Role-Based Access Control (RBAC).
- Attribute-Based Access Control (ABAC).
- Hybrid retrieval combining semantic and keyword search.
- Cross-encoder reranking.
- RAG evaluation using retrieval and generation metrics.
- Advanced observability and distributed tracing.
- Distributed asynchronous document ingestion.
- Automated document lifecycle management.
- Comprehensive load and penetration testing.

---

## Live Demo

Experience the deployed application:

<div align="center">

### Explore Enterprise RAG

[![Launch Application](https://img.shields.io/badge/Launch_Live_Application-00C853?style=for-the-badge&logo=vercel&logoColor=white)](https://enterprise-rag-sukoon2.vercel.app)

[![View Source Code](https://img.shields.io/badge/Explore_Source_Code-181717?style=for-the-badge&logo=github)](https://github.com/atul-vish/Enterprise-RAG)

</div>

---

## About the Developer

**Atul Vishwakarma**

AI/ML Engineer | Generative AI | Retrieval-Augmented Generation | Backend Engineering

Interested in designing and building intelligent AI systems that combine LLMs, information retrieval, secure backend architectures, and real-world application engineering.

- GitHub: [@atul-vish](https://github.com/atul-vish)
- Google Developer Profile: [atul2005](https://g.dev/atul2005)

---

## License

No open-source license has currently been added to this repository.

Until an appropriate license is included, all rights remain with the copyright holder.

---

<div align="center">

### Building Intelligent AI Systems, One Engineering Challenge at a Time.

**If you find this project interesting, consider giving the repository a ⭐**

</div>
