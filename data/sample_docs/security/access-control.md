---
allowed_groups: security-team, leadership, legal
---

# Access Control Policy

**Owner:** Security · **Last revised:** 2026-04-01 · **objectType:** Policy

## Principles

All access at Acme follows **least-privilege** and **need-to-know**. Access is granted by role (RBAC), not by individual request.

## Provisioning

1. New hire access is provisioned automatically by IT from the HRIS role on Day 1.
2. Additional access requires manager approval via a **Jira IT-ACCESS** ticket.
3. Privileged access (admin rights, production systems) requires CISO approval.

## Quarterly access review

Security runs a quarterly access review across all systems marked **Critical** or **High** in the asset register. Managers must certify or revoke each access grant within 10 business days.

## Offboarding

All access is revoked within **4 hours** of an HR separation event. IT has an automated Okta workflow triggered by Workday. Physical access cards are collected before the employee leaves the building.

## Shared accounts

Shared or generic accounts (e.g. `admin`, `root`) are prohibited except for emergency break-glass accounts. Break-glass accounts are vaulted in CyberArk and require a dual-approval workflow.

## Privileged Access Workstations (PAW)

Engineers with production database or infrastructure access must use a dedicated PAW — a hardened laptop with full-disk encryption, no personal email, and EDR installed.
