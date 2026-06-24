"""Verify that the configured Glean instance is reachable.

The Glean SaaS API lives at `https://{GLEAN_INSTANCE}-be.glean.com`. If that
hostname does not resolve, no calls to Indexing/Search/Chat can succeed — the
fix is to set the correct `GLEAN_INSTANCE` in your `.env`.
"""
from __future__ import annotations

import socket
import sys

import httpx

from src.config import get_settings


def main() -> int:
    s = get_settings()
    host = f"{s.glean_instance}-be.glean.com"
    print(f"Configured instance:  {s.glean_instance}")
    print(f"Resolved hostname:    {host}")

    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        ips = sorted({ai[4][0] for ai in infos})
        print(f"DNS:                  OK -> {', '.join(ips)}")
    except socket.gaierror as e:
        print(f"DNS:                  FAIL ({e})")
        print()
        print("Hostname is not resolvable. The instance name is likely wrong.")
        print("How to find the right one:")
        print("  1. Log in at https://app.glean.com with your credentials.")
        print("  2. After login, look at the URL bar — it becomes something like")
        print("     https://<instance>.glean.com/... — that <instance> is what")
        print("     you want in GLEAN_INSTANCE.")
        print("  3. Or ask your Glean admin for the API host.")
        return 2

    url = f"https://{host}/rest/api/v1/search"
    try:
        # OPTIONS / a tiny POST that we expect to 401 without auth — we only need
        # to prove TCP+TLS+HTTP works.
        r = httpx.post(url, json={"query": "x", "pageSize": 1}, timeout=10.0,
                       headers={"Authorization": f"Bearer {s.glean_client_token or 'none'}",
                                "Content-Type": "application/json"})
        print(f"HTTP /search:         {r.status_code}")
        if r.status_code in (200, 400):
            print("                      ↳ reachable + token accepted.")
        elif r.status_code in (401, 403):
            print("                      ↳ reachable but token rejected — verify GLEAN_CLIENT_TOKEN.")
        else:
            print(f"                      ↳ unexpected: {r.text[:200]}")
    except httpx.HTTPError as e:
        print(f"HTTP:                 FAIL ({e})")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
