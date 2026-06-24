"""End-to-end ingest pipeline: load -> diff against manifest -> push to Glean."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.glean_client.indexing import IndexingClient
from src.obs.tracing import get_logger, span

from .loader import LocalDoc, load_directory
from .manifest import Manifest

log = get_logger(__name__)


@dataclass
class IngestStats:
    scanned: int = 0
    new_or_changed: int = 0
    indexed: int = 0
    deleted: int = 0
    failed: int = 0


def run(corpus_dir: Path, manifest_path: Path, *, batch_size: int = 25, prune: bool = True) -> IngestStats:
    """Index all docs under `corpus_dir` that have changed since the last run."""
    stats = IngestStats()
    docs: list[LocalDoc] = load_directory(corpus_dir)
    stats.scanned = len(docs)
    log.info("ingest.scan", count=stats.scanned, corpus_dir=str(corpus_dir))

    manifest = Manifest(manifest_path)
    client = IndexingClient()

    changed: list[LocalDoc] = []
    for d in docs:
        prev = manifest.get_hash(d.doc_id)
        if prev != d.content_hash:
            changed.append(d)
    stats.new_or_changed = len(changed)

    # Bootstrap any groups referenced by ACL'd docs. Glean requires the group
    # to be indexed into the datasource *before* a doc can reference it.
    needed_groups = {g for d in changed for g in d.allowed_groups}
    for g in sorted(needed_groups):
        with span("ingest.group", group=g):
            try:
                client.index_group(g)
            except Exception as e:  # noqa: BLE001
                log.warning("ingest.group_failed", group=g, error=str(e))

    # Index one doc at a time via /indexdocument. For a true daily snapshot of
    # tens of thousands of docs, swap this for /bulkindexdocuments with
    # uploadId + isFirstPage/isLastPage paging.
    for d in changed:
        payload = client.build_document(
            doc_id=d.doc_id,
            title=d.title,
            body_text=d.body,
            view_url=d.view_url,
            updated_at_epoch=d.updated_at_epoch,
            object_type=d.object_type,
            allow_anonymous=not d.allowed_groups,
            allowed_groups=d.allowed_groups or None,
        )
        with span("ingest.doc", doc_id=d.doc_id, object_type=d.object_type):
            try:
                client.index_document(payload)
                manifest.mark_indexed(d.doc_id, d.content_hash)
                stats.indexed += 1
            except Exception as e:  # noqa: BLE001
                stats.failed += 1
                log.error("ingest.doc_failed", doc_id=d.doc_id, error=str(e))

    # Optional prune: docs present in manifest but no longer on disk are tombstoned.
    if prune:
        on_disk_ids = {d.doc_id for d in docs}
        for orphan_id in manifest.all_doc_ids() - on_disk_ids:
            with span("ingest.delete", doc_id=orphan_id):
                try:
                    client.delete_document(orphan_id)
                    manifest.remove(orphan_id)
                    stats.deleted += 1
                except Exception as e:  # noqa: BLE001
                    stats.failed += 1
                    log.error("ingest.delete_failed", doc_id=orphan_id, error=str(e))

    client.close()
    log.info(
        "ingest.done",
        scanned=stats.scanned,
        changed=stats.new_or_changed,
        indexed=stats.indexed,
        deleted=stats.deleted,
        failed=stats.failed,
    )
    return stats
