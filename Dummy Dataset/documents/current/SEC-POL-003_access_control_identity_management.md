---
doc_id: SEC-POL-003
title: Access Control and Identity Management Policy
version: "3.2"
status: Active
effective_date: 2026-03-01
last_reviewed: 2026-02-10
next_review: 2027-02-28
owner: Chief Information Security Officer
approver: Chief Technology Officer
department: Information Security
doc_type: Policy
classification: Internal
access_roles: [ALL_EMPLOYEES]
regions: [GLOBAL]
supersedes: "SEC-POL-003 v3.1"
superseded_by: null
related_docs: [HR-POL-008, SEC-POL-005, SEC-POL-007]
keywords: [password, MFA, privileged access, access review, joiner, leaver, dormant account]
regulatory_refs: [ISO/IEC 27001:2022 Annex A 5.15 to 5.18, 8.2, 8.5]
---

# Access Control and Identity Management Policy

## 1. Purpose
To ensure that only authorised people have access to Company systems, and only to what they need.

## 2. Scope and Applicability
All employees, contractors and service accounts that access Company systems or data worldwide.

## 3. Definitions
- **Privileged account**: an account with administrative rights over systems, databases or cloud infrastructure.
- **PAM**: Privileged Access Management tool.
- **JIT**: just-in-time elevation, where privileges are granted only for a limited time.

## 4. Policy Statement

### 4.1 Authentication

| Control | Requirement |
|---|---|
| Password length | Minimum 14 characters; passphrases encouraged |
| Password rotation | No routine forced rotation. Change only on suspected compromise |
| Lockout | Account locked for 15 minutes after 5 failed attempts |
| Breached passwords | Screened against known-breached lists at every change |
| MFA | Mandatory for all workforce accounts |
| Privileged accounts | Phishing-resistant FIDO2 security keys mandatory |

### 4.2 Privileged access
4.2.1 Privileged access is granted only through PAM with JIT elevation. A session may last at most **8 hours**.
4.2.2 All privileged sessions are logged and the logs are kept for 24 months.
4.2.3 Shared accounts are prohibited except approved break-glass accounts, which are sealed, monitored and rotated after every use.

### 4.3 Joiners, movers and leavers
4.3.1 Access for a new joiner is provisioned within **1 business day** of the start date, based on the role template.
4.3.2 When an employee changes role, access from the previous role is removed within 5 business days.
4.3.3 Leaver access is removed by the **end of the last working day**, and **immediately** for involuntary exits.
4.3.4 Accounts inactive for **90 days** are disabled automatically.

### 4.4 Access reviews

| Scope | Frequency |
|---|---|
| Privileged and production access | Quarterly |
| All other access | Every 6 months |

## 5. Procedure
Access is requested in AxisDesk and approved by the line manager and the system owner. Reviews are run in AxisGRC; reviewers who do not respond within 10 working days are escalated to their Department Head.

## 6. Roles and Responsibilities
The CISO owns the policy. System owners approve and review access. Managers certify team access. IT Operations provisions and removes it.

## 7. Exceptions and Approvals
Exceptions are recorded in the security exceptions register, approved by the CISO, and last no more than 90 days.

## 8. Related Documents
HR-POL-008 Separation Policy; SEC-POL-005 Incident Response Policy; SEC-POL-007 Generative AI Acceptable Use Policy.

## 9. Revision History

| Version | Date | Author | Summary of change | Approved by |
|---|---|---|---|---|
| 3.1 | 01 March 2025 | CISO | Mandated FIDO2 keys for privileged accounts | CTO |
| 3.2 | 01 March 2026 | CISO | Aligned password guidance to current NIST guidance: minimum length raised to 14 characters and routine rotation removed | CTO |

*Fictional document created for RAG testing. Meridian Axis Technologies is not a real company.*
