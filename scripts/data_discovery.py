"""Phase 0 — Data discovery against the Glean sandbox.

Run:
    python -m scripts.data_discovery

Writes a short profile to docs/data_profile.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from src.config import get_settings
from src.glean_client import IndexingClient, SearchClient

PROBE_QUERIES = [
    "",                                # empty -> facets / general scan
    "policy",
    "incident response",
    "remote work",
    "api versioning",
    "expense reimbursement",
    "an obscure phrase that should match nothing zzzzzzz",
]


def main() -> int:
    s = get_settings()
    out_dir = Path("docs")
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "data_profile.md"

    lines: list[str] = [
        "# Data profile — Glean sandbox\n",
        f"- instance: `{s.glean_instance}`",
        f"- datasource: `{s.glean_datasource}`\n",
    ]

    # 1) Datasource config
    try:
        with IndexingClient() as idx:
            cfg = idx.get_datasource_config()
        lines.append("## Datasource config\n")
        lines.append("```json")
        lines.append(json.dumps(cfg, indent=2)[:4000])
        lines.append("```\n")
    except Exception as e:
        lines.append(f"## Datasource config\n\nFAILED: `{e}`\n")

    # 2) Probe queries
    lines.append("## Probe queries\n")
    try:
        with SearchClient() as search:
            for q in PROBE_QUERIES:
                try:
                    resp = search.search(q or "*", page_size=5)
                    results = resp.get("results", []) or []
                    lines.append(f"### `{q!r}` — {len(results)} results")
                    for r in results[:5]:
                        doc = r.get("document") or {}
                        title = doc.get("title") or "(untitled)"
                        url = doc.get("url") or ""
                        lines.append(f"- **{title}** — {url}")
                    lines.append("")
                except Exception as e:
                    lines.append(f"### `{q!r}` — FAILED: `{e}`\n")
    except Exception as e:
        lines.append(f"FAILED to construct SearchClient: `{e}`\n")

    out_file.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
