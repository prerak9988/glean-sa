# Data profile — Glean sandbox

- instance: `aws-sasandbox`
- datasource: `interviewds`

## Datasource config

```json
{
  "name": "CUSTOM_INTERVIEWDS",
  "displayName": "Interview Knowledge Base",
  "datasourceCategory": "KNOWLEDGE_HUB",
  "urlRegex": "https://www.example.com.*",
  "objectDefinitions": [
    {
      "name": "Policy",
      "docCategory": "PUBLISHED_CONTENT"
    },
    {
      "name": "Checklist",
      "docCategory": "PUBLISHED_CONTENT"
    },
    {
      "name": "Runbook",
      "docCategory": "PUBLISHED_CONTENT"
    }
  ],
  "connectorType": "PUSH_API",
  "connectorTypes": [
    "PUSH_API"
  ],
  "trustUrlRegexForViewActivity": true,
  "stripFragmentInCanonicalUrl": true,
  "isUserReferencedByEmail": true,
  "isEntityDatasource": false,
  "isTestDatasource": false
}
```

## Probe queries

### `''` — 5 results
- **Hiring** — https://www.example.com/hiring
- **Values** — https://www.example.com/values
- **Security** — https://www.example.com/security
- **Paid Time Off (PTO) Policy** — https://www.example.com/pto-policy-2025
- **Product Roadmap H2 2024 — Customer-Facing Features** — https://www.example.com/docs/product-roadmap-h2

### `'policy'` — 5 results
- **Leave Policy** — https://www.example.com/docs/leave_policy.txt
- **Remote Work Policy** — https://www.example.com/timesight/timesight-hr-remote-work-policy
- **2024 Employee Benefits & Remote Work Policy** — https://www.example.com/docs/employee-benefits-policy
- **Paid Time Off (PTO) Policy** — https://www.example.com/pto-policy-2025
- **People Policies** — https://www.example.com/people-policies

### `'incident response'` — 5 results
- **Security Incident Response Playbook v2.3** — https://www.example.com/docs/security-incident-response
- **Security** — https://www.example.com/security
- **Incident Management** — https://www.example.com/incident_management
- **Engineering Security Handbook** — https://www.example.com/docs/engineering_security_handbook.txt
- **Data Privacy** — https://www.example.com/data_privacy

### `'remote work'` — 5 results
- **Remote Work Policy** — https://www.example.com/timesight/timesight-hr-remote-work-policy
- **2024 Employee Benefits & Remote Work Policy** — https://www.example.com/docs/employee-benefits-policy
- **Performance Review Process** — https://www.example.com/timesight/timesight-hr-performance-review-process
- **Remote Work and VPN Security Policy** — https://www.example.com/remote-work-security
- **People Policies** — https://www.example.com/people-policies

### `'api versioning'` — 5 results
- **Performance Review Process** — https://www.example.com/timesight/timesight-hr-performance-review-process
- **Product Roadmap H2 2024 — Customer-Facing Features** — https://www.example.com/docs/product-roadmap-h2
- **Remote Work Policy** — https://www.example.com/timesight/timesight-hr-remote-work-policy
- **Code Of Conduct** — https://www.example.com/timesight/timesight-hr-code-of-conduct
- **Communication** — https://www.example.com/communication

### `'expense reimbursement'` — 5 results
- **Expenses** — https://www.example.com/expenses
- **Expense Policy** — https://www.example.com/docs/expense_policy.txt
- **Travel Expense Policy** — https://www.example.com/timesight/timesight-hr-travel-expense-policy
- **Data Privacy** — https://www.example.com/data_privacy
- **Expense and Reimbursement Policy** — https://www.example.com/expense-policy

### `'an obscure phrase that should match nothing zzzzzzz'` — 0 results
