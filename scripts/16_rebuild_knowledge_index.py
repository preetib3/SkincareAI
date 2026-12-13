"""
Rebuild the ChromaDB knowledge index from data/knowledge.

Deletes ONLY the skincare_knowledge collection, then re-indexes all
knowledge documents with the current chunker. Deleting the collection
first prevents stale chunks from earlier builds (for example chunk
numbers that no longer exist) from remaining in the index.

Run from the project root:
    python scripts/16_rebuild_knowledge_index.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import chromadb

from config.settings import CHROMA_DIR, CHROMA_COLLECTION_NAME
from rag.loader import load_documents
from rag.chunker import chunk_documents
from rag.embedder import generate_embeddings
from rag.vector_store import store_chunks


# Same values as the index used in earlier builds of this project.
CHUNK_SIZE = 100
OVERLAP = 20


def delete_knowledge_collection() -> None:
    """Delete only the knowledge collection, if it exists."""

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    existing_names = [
        getattr(collection, "name", collection)
        for collection in client.list_collections()
    ]

    if CHROMA_COLLECTION_NAME in existing_names:
        client.delete_collection(CHROMA_COLLECTION_NAME)
        print(f"Deleted collection: {CHROMA_COLLECTION_NAME}")
    else:
        print(f"No existing collection named {CHROMA_COLLECTION_NAME}.")


def main():
    print("\n=== REBUILD KNOWLEDGE INDEX ===")

    delete_knowledge_collection()

    documents = load_documents()
    chunks = chunk_documents(
        documents,
        chunk_size=CHUNK_SIZE,
        overlap=OVERLAP,
    )

    print(f"Documents loaded: {len(documents)}")
    print(f"Chunks generated: {len(chunks)}")

    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    count = store_chunks(chunks, embeddings)

    print(f"Records stored: {count}")


if __name__ == "__main__":
    main()
