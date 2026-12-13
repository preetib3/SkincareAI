
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from rag.loader import load_documents
from rag.chunker import chunk_documents
from rag.embedder import generate_embeddings
from rag.vector_store import store_chunks, search_similar_chunks


def main():
    documents = load_documents()
    chunks = chunk_documents(documents, chunk_size=100, overlap=20)

    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    count = store_chunks(chunks, embeddings)

    print("\n=== VECTOR STORE TEST ===")
    print("Stored records:", count)

    # Test semantic retrieval
    query = "How can I protect my skin from sunlight?"
    query_embedding = generate_embeddings([query])[0]

    results = search_similar_chunks(query_embedding, top_k=3)

    print("\nQuery:", query)
    print("Retrieved chunks:", len(results))

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["metadata"]["source"])
        print("Chunk:", result["metadata"]["chunk_number"])
        print("Distance:", round(result["distance"], 4))
        print("Text:", result["text"][:250])


if __name__ == "__main__":
    main()
