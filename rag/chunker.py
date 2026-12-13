"""
Split loaded knowledge documents into overlapping text chunks.

Structure-preserving behaviour:
- Original line breaks are kept inside every chunk, so Markdown headings
  such as "### Morning" still start on their own line.
- Chunking is section-aware: a Markdown heading starts a new section when
  the current section already has body text, so short sections (for example
  the Morning routine) are kept together in one chunk where possible.

Preserves source metadata for later citation.
"""

import re
from typing import Dict, List


HEADING_PATTERN = re.compile(r"^\s*#{1,6}\s+")

# A word plus any whitespace that follows it, including newlines.
# Joining these tokens back together reproduces the original text.
TOKEN_PATTERN = re.compile(r"\S+\s*")


def split_into_sections(text: str) -> List[str]:
    """
    Split text into sections at Markdown headings.

    A heading starts a new section only when the current section already
    contains body text, so a title followed directly by a sub-heading
    stays together.
    """

    sections = []
    current_lines = []
    current_has_body = False

    for line in text.splitlines():
        is_heading = bool(HEADING_PATTERN.match(line))

        if is_heading and current_has_body:
            sections.append("\n".join(current_lines).strip("\n"))
            current_lines = []
            current_has_body = False

        current_lines.append(line)

        if line.strip() and not is_heading:
            current_has_body = True

    if current_lines:
        sections.append("\n".join(current_lines).strip("\n"))

    return [section for section in sections if section.strip()]


def _window_section(
    section: str,
    chunk_size: int,
    overlap: int,
) -> List[str]:
    """Split one section into word windows, keeping its line breaks."""

    tokens = TOKEN_PATTERN.findall(section)
    windows = []
    start = 0

    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        window_text = "".join(tokens[start:end]).strip()

        if window_text:
            windows.append(window_text)

        if end == len(tokens):
            break

        start = end - overlap

    return windows


def chunk_documents(
    documents: List[Dict],
    chunk_size: int = 500,
    overlap: int = 100,
) -> List[Dict]:
    """
    Split documents into chunks using word boundaries within sections.

    Args:
        documents: Output from rag.loader.load_documents()
        chunk_size: Maximum approximate number of words per chunk.
        overlap: Number of words repeated between consecutive chunks
            inside the same section.

    Returns:
        List of chunks with text and metadata. Chunk numbers are
        sequential within each source document.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size.")

    chunks = []

    for document in documents:
        text = document.get("text", "").strip()
        metadata = document.get("metadata", {})

        if not text:
            continue

        chunk_number = 0

        for section in split_into_sections(text):
            for window_text in _window_section(section, chunk_size, overlap):
                chunk_number += 1

                chunks.append({
                    "text": window_text,
                    "metadata": {
                        **metadata,
                        "chunk_number": chunk_number,
                    }
                })

    return chunks
