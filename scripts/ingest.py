"""Run the local-corpus ingest pipeline.

Usage:
    python -m scripts.ingest
    python -m scripts.ingest --corpus data/sample_docs --no-prune
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.ingest.pipeline import run


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="data/sample_docs", help="root directory of source documents")
    ap.add_argument("--manifest", default="data/manifest.sqlite", help="SQLite manifest path")
    ap.add_argument("--batch-size", type=int, default=25)
    ap.add_argument("--no-prune", action="store_true", help="do not tombstone deleted docs")
    args = ap.parse_args()

    stats = run(
        corpus_dir=Path(args.corpus),
        manifest_path=Path(args.manifest),
        batch_size=args.batch_size,
        prune=not args.no_prune,
    )
    print(
        f"scanned={stats.scanned} changed={stats.new_or_changed} "
        f"indexed={stats.indexed} deleted={stats.deleted} failed={stats.failed}"
    )
    return 0 if stats.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
