
"""
SkincareAI - AI Assistant Tests

Tests retrieval, source extraction, Ollama generation,
answer verification, abstention and error handling.

Uses mocks: does not require a running Ollama server
or make changes to ChromaDB.
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.assistant import (
    ABSTENTION_MESSAGE,
    generate_answer,
    retrieve_context,
    verify_answer,
    extract_morning_routine,
    extract_skin_type_definition,
)


def make_result(text, source="skincare_basics.md", chunk=1):
    return {
        "text": text,
        "metadata": {
            "source": source,
            "chunk_number": chunk,
            "file_type": ".md",
        },
        "distance": 0.3,
    }


class TestAIAssistant(unittest.TestCase):

    # 1. Input validation

    def test_empty_question_rejected(self):
        with self.assertRaises(ValueError):
            generate_answer("   ")

    # 2. Retrieval and abstention

    @patch("rag.assistant.retrieve_context", return_value=[])
    def test_no_retrieved_context_abstains(self, mock_retrieve):
        result = generate_answer("What is skincare?")

        self.assertEqual(result["answer"], ABSTENTION_MESSAGE)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["retrieved_chunks"], 0)

    @patch("rag.assistant.generate_embeddings", return_value=[1, 2, 3])
    @patch("rag.assistant.search_similar_chunks", return_value=[])
    def test_routine_question_expands_retrieval(
        self, mock_search, mock_embeddings
    ):
        retrieve_context("What is my morning routine?")

        self.assertEqual(mock_embeddings.call_count, 1)
        self.assertEqual(mock_search.call_count, 3)

    # 3. Direct source extraction

    def test_extract_morning_routine(self):
        context = """
### Morning
1. Use a gentle cleanser if needed.
2. Apply a moisturizer suitable for your skin.
3. Apply broad-spectrum sunscreen.

### Evening
1. Cleanse your skin.
"""

        answer = extract_morning_routine(context)

        self.assertIn("gentle cleanser", answer)
        self.assertIn("moisturizer", answer)
        self.assertIn("broad-spectrum sunscreen", answer)
        self.assertEqual(len(answer.splitlines()), 3)

    def test_incomplete_morning_routine_rejected(self):
        context = """
### Morning
1. Use a gentle cleanser.
2. Apply moisturizer.
"""

        self.assertEqual(extract_morning_routine(context), "")

    def test_extract_combination_skin_definition(self):
        context = """
### Combination Skin
Combination skin has characteristics of more than one skin type.
Some areas may feel oily while others feel dry.

### Oily Skin
Oily skin may produce more sebum than needed.
"""

        answer = extract_skin_type_definition(
            context, "Combination Skin"
        )

        self.assertEqual(
            answer,
            "Combination skin has characteristics of more than one skin type."
        )

    @patch(
        "rag.assistant.retrieve_context",
        return_value=[
            make_result("""
### Combination Skin
Combination skin has characteristics of more than one skin type.
Some areas may feel oily while others feel dry.
""")
        ],
    )
    def test_skin_type_question_returns_source_answer(self, mock_retrieve):
        with patch("rag.assistant.ollama.Client") as mock_client:
            result = generate_answer("What is combination skin?")

        self.assertIn("characteristics of more than one skin type",
                      result["answer"])
        self.assertEqual(result["sources"], ["skincare_basics.md"])
        mock_client.assert_not_called()

    @patch(
        "rag.assistant.retrieve_context",
        return_value=[
            make_result("""
### Morning
1. Use a gentle cleanser if needed.
2. Apply a moisturizer suitable for your skin.
3. Apply broad-spectrum sunscreen.
""")
        ],
    )
    def test_morning_question_returns_three_steps(self, mock_retrieve):
        with patch("rag.assistant.ollama.Client") as mock_client:
            result = generate_answer("What is my morning routine?")

        self.assertEqual(len(result["answer"].splitlines()), 3)
        self.assertIn("sunscreen", result["answer"])
        mock_client.assert_not_called()

    # 4. Ollama response and source verification

    @patch(
        "rag.assistant.retrieve_context",
        return_value=[
            make_result(
                "The skin barrier is the outermost protective layer of the skin."
            )
        ],
    )
    def test_supported_ollama_answer(self, mock_retrieve):
        supported_sentence = (
            "The skin barrier is the outermost protective layer of the skin."
        )

        mock_response = {
            "message": {"content": supported_sentence}
        }

        with patch("rag.assistant.ollama.Client") as mock_client:
            mock_client.return_value.chat.return_value = mock_response

            result = generate_answer("What is the skin barrier?")

        self.assertEqual(result["answer"], supported_sentence)
        self.assertEqual(result["retrieved_chunks"], 1)
        self.assertEqual(result["sources"], ["skincare_basics.md"])

    @patch(
        "rag.assistant.retrieve_context",
        return_value=[
            make_result(
                "The skin barrier is the outermost protective layer of the skin."
            )
        ],
    )
    def test_unsupported_ollama_answer_abstains(self, mock_retrieve):
        mock_response = {
            "message": {
                "content": "This product will cure acne permanently."
            }
        }

        with patch("rag.assistant.ollama.Client") as mock_client:
            mock_client.return_value.chat.return_value = mock_response

            result = generate_answer("Tell me about skincare.")

        self.assertEqual(result["answer"], ABSTENTION_MESSAGE)

    def test_answer_verification_rejects_unsupported_text(self):
        context = "Moisturizers can help support the skin barrier."

        answer = "Moisturizers cure every skin condition."

        self.assertEqual(verify_answer(answer, context), "")

    def test_answer_verification_accepts_source_sentence(self):
        sentence = "Moisturizers can help support the skin barrier."

        self.assertEqual(
            verify_answer(sentence, sentence),
            sentence
        )

    # 5. Ollama failure handling

    @patch(
        "rag.assistant.retrieve_context",
        return_value=[
            make_result("A skincare routine includes cleansing.")
        ],
    )
    def test_ollama_connection_error_propagates(self, mock_retrieve):
        with patch(
            "rag.assistant.ollama.Client",
            side_effect=ConnectionError("Ollama unavailable"),
        ):
            with self.assertRaises(ConnectionError):
                generate_answer("What is a skincare routine?")


if __name__ == "__main__":
    print("=" * 65)
    print("SKINCAREAI - AI ASSISTANT TEST SUITE")
    print("=" * 65)

    unittest.main(verbosity=2)
