"""Load local markdown/text documents into a canonical form for indexing."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

DOC_ID_PREFIX = "glean-sa-demo-"


@dataclass
class LocalDoc:
    doc_id: str
    title: str
    body: str
    source_path: Path
    updated_at_epoch: int
    content_hash: str
    object_type: str = "Policy"
    allowed_groups: list[str] = field(default_factory=list)

    @property
    def view_url(self) -> str:
        # Local docs have no canonical web URL; use a stable web URL the
        # datasource's urlRegex will accept (https://www.example.com/...).
        rel = self.source_path.resolve().as_uri().split("sample_docs/", 1)[-1]
        return f"https://www.example.com/glean-sa-demo/{rel}"


def _slug(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()
    return s or "doc"


def _extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
        if stripped:
            return stripped[:120]
    return fallback


def _extract_front_matter_groups(text: str) -> list[str]:
    """Very small front-matter parser for `allowed_groups: a,b` style headers."""
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, flags=re.DOTALL)
    if not m:
        return []
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            if k.strip().lower() == "allowed_groups":
                return [g.strip() for g in v.split(",") if g.strip()]
    return []


def _strip_front_matter(text: str) -> str:
    return re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL)


def _infer_object_type(rel_path: Path, title: str) -> str:
    """Map a local doc to one of the datasource's allowed objectTypes:
    Policy | Checklist | Runbook."""
    name = (rel_path.name + " " + title).lower()
    if "runbook" in name or "incident" in name or "response" in name:
        return "Runbook"
    if "checklist" in name or "onboarding" in name:
        return "Checklist"
    return "Policy"


def load_directory(root: Path) -> list[LocalDoc]:
    docs: list[LocalDoc] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt"}:
            continue
        raw = path.read_text(encoding="utf-8", errors="replace")
        groups = _extract_front_matter_groups(raw)
        body = _strip_front_matter(raw)
        title = _extract_title(body, fallback=path.stem)
        rel = path.relative_to(root)
        doc_id = f"{DOC_ID_PREFIX}{_slug(str(rel.with_suffix('')))}"
        content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        docs.append(
            LocalDoc(
                doc_id=doc_id,
                title=title,
                body=body,
                source_path=path,
                updated_at_epoch=int(path.stat().st_mtime),
                content_hash=content_hash,
                object_type=_infer_object_type(rel, title),
                allowed_groups=groups,
            )
        )
    return docs
