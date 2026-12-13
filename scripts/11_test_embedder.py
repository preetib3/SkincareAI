
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from rag.loader import load_documents
from rag.chunker import chunk_documents
from rag.embedder import generate_embeddings


def main():
    documents = load_documents()
    chunks = chunk_documents(documents, chunk_size=100, overlap=20)

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    print("\n=== EMBEDDER TEST ===")
    print("Chunks:", len(texts))
    print("Embedding shape:", embeddings.shape)
    print("Data type:", embeddings.dtype)
    print("All finite:", embeddings.isfinite().all() if hasattr(embeddings, "isfinite") else __import__("numpy").isfinite(embeddings).all())

    print("\nFirst embedding (first 10 values):")
    print(embeddings[0][:10])


if __name__ == "__main__":
    main()
