---
doc_id: CS-POL-001
title: Customer Support SLA and Escalation Policy
version: "4.2"
status: Active
effective_date: 2026-04-01
last_reviewed: 2026-03-15
next_review: 2027-03-31
owner: Head of Customer Success
approver: Chief Operating Officer
department: Customer Success
doc_type: Policy
classification: Internal
access_roles: [ALL_EMPLOYEES]
regions: [GLOBAL]
supersedes: "CS-POL-001 v4.1"
superseded_by: null
related_docs: [SEC-POL-005]
keywords: [support SLA, P1, priority, escalation, uptime, service credit, maintenance window]
regulatory_refs: []
---

# Customer Support SLA and Escalation Policy

## 1. Purpose
To set response and resolution targets for customer support on the AxisCloud platform.

## 2. Scope and Applicability
All AxisCloud customers on the Premium or Standard support tier.

## 3. Definitions
- **Business hours**: 09:00 to 18:00 local time, Monday to Friday, excluding public holidays.
- **Premium tier**: 24x7 coverage for P1 and P2.
- **Standard tier**: business hours only for all priorities.

## 4. Policy Statement

### 4.1 Priorities and targets: Premium tier

| Priority | Definition | First response | Updates | Resolution or workaround target |
|---|---|---|---|---|
| P1 Critical | Production down or data loss | 15 minutes, 24x7 | Every 30 minutes | 4 hours |
| P2 High | Major feature impaired, no workaround | 1 hour, 24x7 | Every 4 hours | 1 business day |
| P3 Medium | Partial impairment, workaround exists | 4 business hours | Daily | 3 business days |
| P4 Low | Question or cosmetic issue | 1 business day | Every 3 business days | 10 business days or next release |

### 4.2 Standard tier
4.2.1 Support is provided in business hours only for all priorities.
4.2.2 First response: **P1 within 1 business hour**; **P2 within 4 business hours**; P3 and P4 as in the Premium table.
4.2.3 Resolution targets count business hours only.

### 4.3 Escalation
4.3.1 At **75% of the resolution target**, the ticket escalates to the Duty Manager.
4.3.2 On breach of the target, it escalates to the Head of Customer Success.
4.3.3 A second P1 for the same customer within 30 days triggers an executive review.

### 4.4 Uptime and service credits
AxisCloud monthly uptime commitment is **99.9%**.

| Monthly uptime | Service credit (of monthly fee) |
|---|---|
| Below 99.9% | 5% |
| Below 99.5% | 10% |
| Below 99.0% | 25% |

Credits must be claimed within **30 days** of the end of the month. Scheduled maintenance, force majeure and customer-caused outages are excluded.

### 4.5 Maintenance
The maintenance window is **Sunday 02:00 to 06:00 IST**, with at least **5 days notice**.

## 5. Procedure
Tickets are logged in AxisDesk. Time spent waiting for the customer stops the clock. A written post-incident report is sent for every P1 within 5 business days.

## 6. Roles and Responsibilities
The Duty Manager owns day-to-day escalation. The Head of Customer Success owns SLA reporting to the COO monthly.

## 7. Exceptions and Approvals
Custom SLAs in a customer contract override this policy and need approval under LEG-POL-006.

## 8. Related Documents
SEC-POL-005 Incident Response and Breach Notification Policy.

## 9. Revision History

| Version | Date | Author | Summary of change | Approved by |
|---|---|---|---|---|
| 4.1 | 01 April 2025 | Head of Customer Success | Added the Standard tier | COO |
| 4.2 | 01 April 2026 | Head of Customer Success | Added the 25% service credit band for uptime below 99.0% | COO |

*Fictional document created for RAG testing. Meridian Axis Technologies is not a real company.*
