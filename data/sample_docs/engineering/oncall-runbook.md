# Engineering On-Call Runbook

**Owner:** Engineering · **Last revised:** 2026-05-20 · **objectType:** Runbook

## Rotation

On-call shifts run Sunday 17:00 → Sunday 17:00 Pacific. Each squad maintains a primary and a secondary on-call engineer. The schedule is managed in PagerDuty service `acme-eng-oncall`.

## Responsibilities

- Acknowledge PagerDuty pages within **5 minutes**.
- Resolve or escalate within **30 minutes** for SEV1/SEV2.
- Update the Slack incident channel (`#incidents`) at least every 30 minutes.

## Tools

| Tool | Purpose | URL |
| --- | --- | --- |
| PagerDuty | Alerting & escalation | pagerduty.com/acme |
| Datadog | Metrics, traces, logs | app.datadoghq.com |
| Runscope | API health checks | — |
| AWS Console | Infrastructure | — |

## Escalation path

1. Primary on-call
2. Secondary on-call (if no ACK in 5 min)
3. Engineering Manager
4. VP Engineering
5. CTO (SEV1 only)

## Shift handover

Before ending a shift, write a handover note in the `#oncall-handover` Slack channel covering: open incidents, degraded services, known flaky alerts.

## Compensation

On-call engineers receive a **$150/week stipend** for primary and **$75/week** for secondary. Compensation is processed via the monthly payroll cycle.
