---
doc_id: SEC-POL-007
title: Generative AI and LLM Acceptable Use Policy
version: "2.0"
status: Active
effective_date: 2025-10-01
last_reviewed: 2025-09-20
next_review: 2026-09-30
owner: Chief Information Security Officer
approver: Chief Executive Officer
department: Information Security
doc_type: Policy
classification: Internal
access_roles: [ALL_EMPLOYEES]
regions: [GLOBAL]
supersedes: "SEC-POL-007 v1.0"
superseded_by: null
related_docs: [SEC-POL-005, HR-POL-003]
keywords: [generative AI, LLM, MeridianGPT, approved tools register, data classification, human review, AI governance committee]
regulatory_refs: [DPDP Act 2023, GDPR, EU AI Act]
---

# Generative AI and LLM Acceptable Use Policy

## 1. Purpose
To let employees use generative AI safely and productively without leaking Company, customer or personal data.

## 2. Scope and Applicability
All employees and contractors, and all AI tools, including chat assistants, coding assistants, AI features embedded in other software, and AI agents.

## 3. Definitions
- **Approved AI Tools Register**: the list of AI tools approved by the AI Governance Committee.
- **MeridianGPT**: the Company's internal AI assistant, which runs in a controlled environment.
- **AI Governance Committee**: the CISO, DPO, General Counsel, CTO and CHRO.

## 4. Policy Statement
4.1 Only tools on the **Approved AI Tools Register** may be used for Company work, for example MeridianGPT and enterprise-contracted LLM APIs with zero data retention.
4.2 Personal or free-tier AI accounts must **not** be used for Company work.
4.3 What data may go into which tool:

| Data class | MeridianGPT | Other approved tools | Any other tool |
|---|---|---|---|
| Public | Allowed | Allowed | Allowed |
| Internal | Allowed | Allowed | Not allowed |
| Confidential | Allowed | Only after DPO and CISO approve the use case | Not allowed |
| Restricted | Allowed (controlled environment only) | Not allowed | Not allowed |

4.4 Output used for customer-facing, legal, financial, HR or production-code purposes must be reviewed by a qualified human before use.
4.5 AI use cases are risk-tiered by the AI Governance Committee as **Low, Medium, High or Prohibited**. Prohibited uses include fully automated hiring or firing decisions and social scoring of individuals.
4.6 A Data Protection Impact Assessment is required before personal data is processed by a new AI use case.
4.7 AI agents must follow least privilege and must not hold standing production access.

## 5. Procedure
Request a new tool or use case through AxisDesk ("AI Use Case"). The Committee decides within 10 working days. Suspected leaks of data into an AI tool are reported under SEC-POL-005 **within 1 hour of discovery**.

## 6. Roles and Responsibilities
The CISO maintains the Register. The DPO reviews privacy impact. Managers ensure their teams use only approved tools.

## 7. Exceptions and Approvals
Exceptions are approved in writing by the CISO and the DPO and recorded in the exceptions register.

## 8. Related Documents
SEC-POL-005 Incident Response Policy; HR-POL-003 Hybrid and Remote Work Policy.

## 9. Revision History

| Version | Date | Author | Summary of change | Approved by |
|---|---|---|---|---|
| 1.0 | 15 April 2024 | CISO | Interim guidance (now archived) | CEO |
| 2.0 | 01 October 2025 | CISO | Replaced interim guidance after a near miss in which source code was pasted into a public tool: public AI tools banned for work, the Register and use-case approval introduced, human-review rules added | CEO |

*Fictional document created for RAG testing. Meridian Axis Technologies is not a real company.*
