
"""
Load knowledge documents from the data/knowledge directory.
Supports Markdown, text, and PDF files.
"""

from pathlib import Path
from typing import Dict, List

from pypdf import PdfReader

from config.settings import BASE_DIR


KNOWLEDGE_DIR = BASE_DIR / "data" / "knowledge"

SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf"}


def load_documents() -> List[Dict]:
    """
    Load all supported knowledge documents.

    Returns:
        List of dictionaries containing:
        - text: document content
        - metadata: source filename and file type
    """

    documents = []

    if not KNOWLEDGE_DIR.exists():
        raise FileNotFoundError(
            f"Knowledge directory not found: {KNOWLEDGE_DIR}"
        )

    for file_path in sorted(KNOWLEDGE_DIR.rglob("*")):

        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        try:
            if file_path.suffix.lower() == ".pdf":
                reader = PdfReader(str(file_path))

                text = "\n".join(
                    page.extract_text() or ""
                    for page in reader.pages
                )

            else:
                text = file_path.read_text(
                    encoding="utf-8",
                    errors="replace"
                )

            text = text.strip()

            if not text:
                print(f"WARNING: Empty document skipped: {file_path.name}")
                continue

            documents.append({
                "text": text,
                "metadata": {
                    "source": file_path.name,
                    "file_type": file_path.suffix.lower(),
                }
            })

        except Exception as exc:
            print(f"WARNING: Could not load {file_path.name}: {exc}")

    return documents
