# Meridian Axis Technologies: Sample Policy Dataset for Enterprise RAG

A small, fictional corpus of 12 company policy documents (10 current, 2 superseded versions), written to look like the internal policies of a ~3,400-employee Indian technology company with US and UK offices. All names, numbers and policies are invented. Statutory references are included for realism only and are not legal advice.

## What's inside

| Path | Contents |
|---|---|
| `Meridian_Axis_Policy_Handbook.pdf` | All 12 documents in one PDF (cover page, contents, 33 pages) |
| `pdf/` | One PDF per document, for testing PDF loaders and chunking |
| `documents/current/` | 10 current policies in Markdown with YAML front matter |
| `documents/superseded/` | 2 older versions (HR-POL-003 v2.1, SEC-POL-007 v1.0) |
| `metadata/documents_index.csv` | One row per document: ID, version, status, class, access roles, region, dates, owner |
| `metadata/documents_metadata.json` | Same metadata as JSON, for filter fields |
| `evaluation/eval_questions.json` | 28 test questions with expected answers and source clauses |

## The documents

| ID | Title | Status | Class. |
|---|---|---|---|
| HR-POL-002 | Leave Policy (India) | Active | Internal |
| HR-POL-003 v3.0 | Hybrid and Remote Work Policy | Active | Internal |
| HR-POL-003 v2.1 | Hybrid and Remote Work Policy | Superseded | Internal |
| HR-POL-008 | Separation, Exit and Full-and-Final Settlement | Active | Internal |
| SEC-POL-003 | Access Control and Identity Management | Active | Internal |
| SEC-POL-005 | Incident Response and Breach Notification | Active | Confidential |
| SEC-POL-007 v2.0 | Generative AI and LLM Acceptable Use | Active (review overdue) | Internal |
| SEC-POL-007 v1.0 | Generative AI Interim Guidance | Superseded | Internal |
| FIN-POL-001 | Travel and Expense | Active | Internal |
| FIN-POL-003 | Delegation of Authority Matrix | Active | Confidential |
| LEG-POL-002 | Anti-Bribery, Gifts and Hospitality | Active | Internal |
| CS-POL-001 | Customer Support SLA and Escalation | Active | Internal |

## What the corpus is built to test

- **Version conflicts:** the hybrid-work policy and the AI policy each have an old and a new version with different rules. The gift limit changed from INR 10,000 to INR 5,000 (see the revision history of LEG-POL-002). Questions with an "as of" date need the right version.
- **Multi-document answers:** leaver access (HR-POL-008 plus SEC-POL-003), notice period and settlement (HR-POL-008 plus HR-POL-002).
- **Access control:** SEC-POL-005 and FIN-POL-003 are Confidential. The `access_roles` field lists who may see them. Use it as a retrieval filter and test that an ordinary employee does not get them.
- **Tables and numbered clauses:** most numbers are in tables or clauses such as 4.2.1, so you can test table parsing and clause-level citations.
- **Unanswerable questions:** e.g. stock options, UK maternity leave.
- **Stale metadata:** SEC-POL-007 is Active but its `next_review` date (30 September 2026) has passed.
- **Dangling references:** these policies are cited but not included, so answers that depend on them should say the source is missing: HR-POL-007, HR-POL-009, FIN-POL-004, SEC-POL-006, PRV-POL-001, LEG-POL-006.

## How to use

1. Ingest the Markdown files (the front matter gives you metadata) or the PDFs.
2. Keep `doc_id`, `version`, `status`, `classification`, `access_roles` and `regions` as metadata on every chunk.
3. For questions about the present, filter to `status = Active`. For historical questions, allow superseded versions.
4. Score your system against `evaluation/eval_questions.json`: answer correctness, correct document and clause cited, refusal on unanswerable questions, and no leakage of restricted documents.

## Shared company facts

Founded 2011, headquartered in Bengaluru (offices in Pune, Indore, Austin and London). Fiscal year April to March. Grades G1 to G10 grouped into Bands A (G1 to G3), B (G4 to G5), C (G6 to G7), D (G8 to G9), E (G10). Internal systems: AxisPeople (HR), AxisDesk (tickets), AxisSpend (expenses), AxisBuy (procurement), AxisGRC (compliance), MeridianGPT (AI assistant). The product is AxisCloud, a workflow and compliance platform.

*Fictional dataset created for RAG testing. Meridian Axis Technologies is not a real company.*
