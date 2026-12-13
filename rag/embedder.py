
"""
Generate semantic embeddings using Sentence Transformers.
Uses CPU by default for compatibility.
"""

from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None


def get_embedding_model():
    """Load the embedding model once and reuse it."""
    global _model

    if _model is None:
        print(f"Loading embedding model: {MODEL_NAME}")
        _model = SentenceTransformer(
            MODEL_NAME,
            device="cpu",
        )

    return _model


def generate_embeddings(texts: List[str]) -> np.ndarray:
    """
    Generate normalized semantic embeddings.

    Returns:
        NumPy array with shape (number of texts, embedding dimensions).
    """

    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    if not all(isinstance(text, str) and text.strip() for text in texts):
        raise ValueError("Every input must be a non-empty string.")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    return np.asarray(embeddings, dtype=np.float32)

