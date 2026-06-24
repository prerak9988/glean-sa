# API Versioning Policy

**Owner:** Platform Engineering
**Last updated:** 2026-04-03

Acme's public REST APIs follow semantic versioning at the **major version** level only. The version is encoded in the URL path: `/v1/`, `/v2/`, etc.

## Deprecation policy
- A major version is supported for **18 months** after the next major version ships.
- A `Deprecation: true` and `Sunset: <RFC-3339 date>` header is added six months before removal.
- The deprecation timeline is also announced in the changelog and to every customer with traffic on the version in the last 30 days.

## Backwards compatibility
Within a major version, the following changes are considered **non-breaking** and may ship at any time:
- Adding a new field to a response.
- Adding a new optional parameter to a request.
- Adding a new endpoint.
- Loosening a validation constraint.

The following are **breaking** and require a new major version:
- Removing or renaming a field.
- Changing the type of a field.
- Tightening a validation constraint.
- Changing default behavior in a way observable to clients.

## Internal RPC services
gRPC services follow protobuf evolution rules instead of URL versioning. Reserved field numbers must never be reused.
