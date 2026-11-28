"""입력 문서(PDF·DOCX·MD·TXT) → 텍스트."""
from __future__ import annotations

from pathlib import Path

SUPPORTED = {".pdf", ".docx", ".md", ".markdown", ".txt"}


def is_non_document(f: Path) -> bool:
    """inputs/ 안의 링크 목록 등 이력서가 아닌 파일."""
    return f.name.startswith(".") or "urls" in f.stem.lower()


def read_document(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
    if ext == ".docx":
        import docx
        d = docx.Document(str(path))
        parts = [p.text for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return "\n".join(parts)
    if ext in {".md", ".markdown", ".txt"}:
        return path.read_text(encoding="utf-8")
    raise ValueError(f"지원하지 않는 형식: {path.name}")


def collect(paths: list[Path]) -> list[tuple[Path, str]]:
    files: list[Path] = []
    for p in paths:
        p = p.expanduser()
        if p.is_dir():
            files += sorted(f for f in p.rglob("*")
                            if f.suffix.lower() in SUPPORTED and not is_non_document(f))
        elif p.exists():
            files.append(p)
        else:
            raise FileNotFoundError(p)
    return [(f, read_document(f)) for f in files]
