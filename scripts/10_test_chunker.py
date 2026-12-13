"""
SkincareAI - Chunker test.

Checks that the knowledge document is split into chunks without losing or
reordering words, that line breaks and Markdown headings are kept, and that
the Morning and Evening routine sections stay complete within one chunk.

Exits with a non-zero code if any check fails.

Run from the project root:
    python scripts\\10_test_chunker.py
"""

import re
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from rag.loader import load_documents
from rag.chunker import chunk_documents

CHUNK_SIZE = 100
OVERLAP = 20
SOURCE_NAME = "skincare_basics.md"

# Step counts in the knowledge file's routine sections.
ROUTINE_STEP_COUNTS = {"Morning": 3, "Evening": 2}


def _heading_pattern(name):
    return re.compile(rf"^#{{1,6}}\s*{name}\s*$", re.IGNORECASE)


def _steps_after_heading(text, name):
    """Count numbered steps under the named heading, stopping at the next heading."""
    pattern = _heading_pattern(name)
    inside = False
    steps = 0

    for line in text.splitlines():
        stripped = line.strip()

        if pattern.match(stripped):
            inside = True
            continue

        if inside and re.match(r"^#{1,6}\s+", stripped):
            break

        if inside and re.match(r"^\d+[.)]\s+", stripped):
            steps += 1

    return steps


class TestChunker(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        documents = load_documents()
        cls.documents = [
            document for document in documents
            if document["metadata"].get("source") == SOURCE_NAME
        ]
        cls.source_text = cls.documents[0]["text"].strip() if cls.documents else ""
        cls.chunks = chunk_documents(
            cls.documents,
            chunk_size=CHUNK_SIZE,
            overlap=OVERLAP,
        )

    def test_knowledge_document_is_loaded(self):
        self.assertEqual(len(self.documents), 1, f"{SOURCE_NAME} was not loaded")

    def test_chunks_are_produced(self):
        self.assertGreater(len(self.chunks), 1)

    def test_line_breaks_are_kept(self):
        self.assertTrue(
            any("\n" in chunk["text"] for chunk in self.chunks),
            "No chunk contains a line break; structure was lost.",
        )

    def test_no_words_lost_or_reordered(self):
        no_overlap = chunk_documents(
            self.documents,
            chunk_size=CHUNK_SIZE,
            overlap=0,
        )
        rebuilt = " ".join(
            " ".join(chunk["text"].split()) for chunk in no_overlap
        ).split()

        self.assertEqual(rebuilt, self.source_text.split())

    def test_chunk_size_limit_respected(self):
        for chunk in self.chunks:
            word_count = len(chunk["text"].split())
            self.assertLessEqual(
                word_count,
                CHUNK_SIZE,
                f"chunk {chunk['metadata']['chunk_number']} has {word_count} words",
            )

    def test_chunk_numbers_are_sequential(self):
        numbers = [chunk["metadata"]["chunk_number"] for chunk in self.chunks]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_routine_headings_are_present_in_chunks(self):
        for name in ROUTINE_STEP_COUNTS:
            with self.subTest(routine=name):
                found = [
                    chunk for chunk in self.chunks
                    if any(
                        _heading_pattern(name).match(line.strip())
                        for line in chunk["text"].splitlines()
                    )
                ]
                self.assertGreaterEqual(
                    len(found), 1,
                    f"'### {name}' heading does not start a line in any chunk",
                )

    def test_routine_sections_are_complete_in_one_chunk(self):
        for name, expected_steps in ROUTINE_STEP_COUNTS.items():
            with self.subTest(routine=name):
                matching = [
                    chunk for chunk in self.chunks
                    if any(
                        _heading_pattern(name).match(line.strip())
                        for line in chunk["text"].splitlines()
                    )
                ]
                self.assertTrue(matching, f"no chunk contains the {name} heading")
                steps = _steps_after_heading(matching[0]
["text"], name)
                self.assertEqual(
                    steps,
                    expected_steps,
                    f"{name} routine has {steps} steps in its chunk, "
                    f"expected {expected_steps}",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
