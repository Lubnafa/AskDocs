"""Utilities for chunking documents."""

from __future__ import annotations

from typing import Iterable, List

from langchain.text_splitter import RecursiveCharacterTextSplitter


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    separators: Iterable[str] | None = None,
) -> List[str]:
    """Split text into overlapping chunks suitable for embedding."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=list(separators) if separators else None,
    )
    return splitter.split_text(text)


