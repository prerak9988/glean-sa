# Production Incident Response Runbook

**Owner:** SRE
**Severity scale:** SEV1 (outage) > SEV2 (major degradation) > SEV3 (minor)

## When to declare an incident
Declare an incident when **any** of the following are true for more than 5 minutes:
- Customer-facing 5xx rate above 1% on the public API.
- Login success rate below 95%.
- Background job backlog growing for 10+ minutes with no recovery trend.

## First 15 minutes
1. Page the on-call engineer via PagerDuty service `acme-prod-api`.
2. Open the incident channel `#inc-YYYYMMDD-<slug>` in Slack.
3. Start a Zoom bridge from the channel topic.
4. Assign three roles: **Incident Commander**, **Comms Lead**, **Scribe**.
5. Post initial status to the public status page within 10 minutes of declaration.

## Mitigation order
1. **Roll back** the most recent deploy if the incident started within 60 minutes of a release.
2. **Disable the feature flag** correlated with the affected surface, if one exists.
3. **Scale up** the affected tier (`kubectl scale deploy <name> --replicas=2x`).
4. **Engage the relevant on-call**: DB on-call for storage issues, networking on-call for connectivity.

## Communication
- Update the status page at least every 30 minutes during a SEV1.
- Send an executive summary to `leadership@acme.com` within 1 hour of SEV1 declaration.
- A blameless postmortem is required within 5 business days for any SEV1 or SEV2.

## Tooling links
- Dashboards: Grafana folder "Prod / API".
- Logs: Datadog index `service:acme-api env:prod`.
- Traces: Datadog APM, service `acme-api`.
