# Software Procurement Policy

**Owner:** IT / Finance · **Last revised:** 2026-03-10 · **objectType:** Policy

## Approved software catalog

Before requesting new software, check the **IT software catalog** in Okta. Using unlicensed or unapproved software violates this policy and Acme's SOC 2 obligations.

## Requesting new software

1. Submit a **Software Request** ticket in Jira (project: IT-PROC).
2. Include: name, vendor, monthly/annual cost, number of seats, business justification, data classification of data it will access.
3. IT Security reviews for SSO compatibility and data residency within 5 business days.
4. Finance approves budget if > $500/year.
5. Legal reviews vendor DPA for any software touching PII.

## Cost thresholds and approvers

| Annual cost | Approver |
| --- | --- |
| < $500 | Manager |
| $500 – $5,000 | Director |
| $5,000 – $25,000 | VP |
| > $25,000 | CFO |

## SaaS data classification

Software that will store **Restricted** data (PII, financial records, source code) requires a full security review and signed BAA/DPA before provisioning.

## Renewals

IT will notify the budget owner 60 days before a SaaS renewal. Auto-renewing without a review is prohibited for contracts > $5,000/year.
