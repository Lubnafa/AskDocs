"""Document parsing utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader


def parse_pdf(path: Path) -> str:
    """Extract text from a PDF file using PyPDF."""

    reader = PdfReader(path)
    pages: Iterable[str] = (page.extract_text() or "" for page in reader.pages)
    return "\n".join(pages)


def parse_text(path: Path) -> str:
    """Read raw text from a file."""

    return path.read_text(encoding="utf-8")


def parse_ehr_json(path: Path) -> str:
    """Normalize structured EHR JSON payloads into narrative text."""

    data = json.loads(path.read_text(encoding="utf-8"))
    sections = []
    for section, content in data.items():
        if isinstance(content, list):
            joined = "\n".join(_normalize_value(value) for value in content)
        else:
            joined = _normalize_value(content)
        sections.append(f"## {section}\n{joined}")
    return "\n\n".join(sections)


def _normalize_value(value: object) -> str:
    if isinstance(value, dict):
        return "\n".join(f"{key}: {val}" for key, val in value.items())
    return str(value)


