"""
SkincareAI - Routine routing tests.

Covers the clarification rule for routine questions with no time of day,
and confirms that definition questions and period-specific questions
keep their existing paths.

Uses mocks: does not require Ollama, ChromaDB or the embedding model.
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.assistant import (
    ROUTINE_CLARIFICATION_MESSAGE,
    generate_answer,
    needs_routine_clarification,
)


class TestRoutineClarification(unittest.TestCase):

    def test_request_without_period_asks_clarification(self):
        for question in [
            "What routine should I follow?",
            "What is my routine?",
            "Give me my routine",
            "Show me a routine",
        ]:
            with self.subTest(question=question):
                self.assertTrue(needs_routine_clarification(question))

    def test_definition_without_period_is_not_clarified(self):
        for question in [
            "What is a skincare routine?",
            "Define a skincare routine",
            "What is a routine?",
        ]:
            with self.subTest(question=question):
                self.assertFalse(needs_routine_clarification(question))

    def test_period_named_is_not_clarified(self):
        for question in [
            "What is my morning routine?",
            "What should I do in my evening routine?",
            "What routine should I follow at night?",
            "Morning and evening routine please",
        ]:
            with self.subTest(question=question):
                self.assertFalse(needs_routine_clarification(question))

    def test_non_routine_question_is_not_clarified(self):
        self.assertFalse(
            needs_routine_clarification("Should I use sunscreen?")
        )

    @patch("rag.assistant.retrieve_context")
    def test_clarification_makes_no_retrieval_or_model_call(
        self, mock_retrieve
    ):
        with patch("rag.assistant.ollama.Client") as mock_client:
            result = generate_answer("What routine should I follow?")

        self.assertEqual(result["answer"], ROUTINE_CLARIFICATION_MESSAGE)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["retrieved_chunks"], 0)
        mock_retrieve.assert_not_called()
        mock_client.assert_not_called()

    @patch("rag.assistant.retrieve_context", return_value=[])
    def test_definition_question_still_uses_general_path(self, mock_retrieve):
        # With no retrieved context the general path abstains. The point
        # of the test is that retrieval runs, so the question was not
        # short-circuited by the clarification rule.
        result = generate_answer("What is a skincare routine?")

        mock_retrieve.assert_called_once()
        self.assertNotEqual(
            result["answer"], ROUTINE_CLARIFICATION_MESSAGE
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
