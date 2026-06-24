# Data Retention & Deletion Policy

**Owner:** Legal / Security · **Last revised:** 2026-02-28 · **objectType:** Policy

## Retention schedule

| Data category | Retention period | Storage location |
| --- | --- | --- |
| Employee records | 7 years post-separation | Workday |
| Customer contracts | 10 years post-expiry | DocuSign + GCS |
| Financial records | 7 years | NetSuite |
| Audit logs (SOC 2) | 1 year minimum, 3 years preferred | Splunk / Cloud Logging |
| Chat & email (business) | 3 years | Google Vault |
| Support tickets | 5 years | Zendesk |
| Marketing analytics | 2 years | BigQuery |
| Application logs | 90 days | Cloud Logging |

## Deletion process

1. Legal Hold check — before deleting any dataset, confirm it is not under a legal hold in the Legal Hold Register (SharePoint).
2. Submit a **Data Deletion Request** in the IT Jira project.
3. Data owner and Legal sign off.
4. Deletion carried out by IT; a destruction certificate is filed.

## Right to erasure (GDPR Art. 17)

Customer or employee erasure requests must be acknowledged within **72 hours** and fulfilled within **30 days**. Route requests to privacy@acme.com.

## Exceptions

Regulatory requirements (SEC, FINRA, HIPAA) override the schedule above for applicable data. Contact Legal for guidance.
