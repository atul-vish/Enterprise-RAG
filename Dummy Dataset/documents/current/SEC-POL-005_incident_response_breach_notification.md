---
doc_id: SEC-POL-005
title: Incident Response and Breach Notification Policy
version: "4.0"
status: Active
effective_date: 2026-05-01
last_reviewed: 2026-04-15
next_review: 2027-04-30
owner: Chief Information Security Officer
approver: Chief Executive Officer
department: Information Security
doc_type: Policy
classification: Confidential
access_roles: [SECURITY_TEAM, IT_OPS, MANAGERS, EXECUTIVES, LEGAL_COMPLIANCE]
regions: [GLOBAL]
supersedes: "SEC-POL-005 v3.4"
superseded_by: null
related_docs: [SEC-POL-003, SEC-POL-006, PRV-POL-001]
keywords: [security incident, severity, SEV1, breach notification, GDPR 72 hours, CERT-In, DPO, post-incident review]
regulatory_refs: [GDPR Art. 33, UK GDPR, DPDP Act 2023, CERT-In Directions 2022]
---

# Incident Response and Breach Notification Policy

## 1. Purpose
To make sure security incidents and personal data breaches are detected, contained, escalated and notified on time.

## 2. Scope and Applicability
All employees, contractors and vendors handling Company systems or data, in every region.

## 3. Definitions
- **Incident**: an event that actually or potentially compromises confidentiality, integrity or availability of information or systems.
- **Personal Data Breach**: an incident involving unauthorised access to, loss of, or disclosure of personal data.
- **Incident Commander (IC)**: the person leading the response.

## 4. Policy Statement

### 4.1 Severity levels

| Level | Definition | Escalation time |
|---|---|---|
| SEV1 Critical | Confirmed compromise of Restricted data, or major outage of a Tier 1 service | CISO notified within 30 minutes; Incident Commander assigned within 1 hour |
| SEV2 High | Contained compromise of Confidential data, or serious degradation of a Tier 1 or 2 service | CISO notified within 2 hours |
| SEV3 Medium | Limited impact, no sensitive data involved | Handled by the next business day |
| SEV4 Low | Policy violation or near miss | Reviewed weekly |

4.1.1 Anyone who suspects an incident must report it immediately, and **no later than 1 hour after discovery**, to security@meridianaxis.example or via AxisDesk (category "Security").

### 4.2 Notification timelines

| Who or what | Deadline |
|---|---|
| DPO informed of a confirmed personal data breach | Within 2 hours of confirmation |
| Decision on regulatory notification | Within 24 hours of confirmation |
| GDPR and UK GDPR supervisory authority | Within 72 hours of becoming aware |
| India: Data Protection Board and affected Data Principals | As required by the DPDP Act and Rules |
| CERT-In (India) | Within 6 hours of noticing a reportable cyber incident |
| Vendor to the Company | Within 24 hours of the vendor discovering an incident affecting Company data |

### 4.3 Response phases
Detect and report; triage and classify; contain; eradicate and recover; notify; review. Evidence must be preserved and handled only by the Security team.

### 4.4 Post-incident review
A blameless post-incident review is held within **5 working days** of closure for every SEV1 and SEV2 incident. Actions are tracked in AxisGRC.

## 5. Roles and Responsibilities
The CISO owns the policy and can declare an incident. The IC leads response; the DPO decides on privacy notifications with the General Counsel; the Communications lead handles customer and media statements.

## 6. Exceptions and Approvals
No exceptions apply to reporting timelines.

## 7. Related Documents
SEC-POL-003 Access Control Policy; SEC-POL-006 Vulnerability Management Policy; PRV-POL-001 Data Privacy Policy.

## 8. Escalation contacts

| Role | Contact |
|---|---|
| Security Operations (24x7) | security@meridianaxis.example, ext. 4400 |
| CISO | ext. 4410 |
| DPO | privacy@meridianaxis.example, ext. 4420 |
| Legal and Compliance | compliance@meridianaxis.example, ext. 4430 |

## 9. Revision History

| Version | Date | Author | Summary of change | Approved by |
|---|---|---|---|---|
| 3.4 | 01 May 2025 | CISO | Added vendor 24-hour notification duty | CEO |
| 4.0 | 01 May 2026 | CISO | Added CERT-In 6-hour reporting and the 1-hour employee reporting rule after a delayed phishing report in January 2026 | CEO |

*Fictional document created for RAG testing. Meridian Axis Technologies is not a real company.*
