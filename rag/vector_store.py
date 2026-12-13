
"""
Persistent ChromaDB vector store for SkincareAI.
Stores pre-generated embeddings and retrieves relevant chunks.
"""

from typing import Dict, List

import chromadb

from config.settings import (
    CHROMA_DIR,
    CHROMA_COLLECTION_NAME,
)


def get_collection():
    """Create or retrieve the persistent ChromaDB collection."""

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    collection = client.get_or_create_collection(
        name=CHROMA_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    return collection


def store_chunks(chunks: List[Dict], embeddings) -> int:
    """Store chunks and their pre-generated embeddings."""

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count must match.")

    if not chunks:
        return 0

    collection = get_collection()

    ids = []
    texts = []
    metadatas = []
    vectors = []

    for index, (chunk, embedding) in enumerate(
        zip(chunks, embeddings)
    ):
        metadata = chunk.get("metadata", {})

        source = str(metadata.get("source", "unknown"))
        chunk_number = int(
            metadata.get("chunk_number", index + 1)
        )

        record_id = f"{source}_{chunk_number}"

        ids.append(record_id)
        texts.append(chunk["text"])

        metadatas.append({
            "source": source,
            "chunk_number": chunk_number,
            "file_type": str(metadata.get("file_type", "")),
        })

        vectors.append(embedding.tolist())

    collection.upsert(
        ids=ids,
        documents=texts,
        metadatas=metadatas,
        embeddings=vectors,
    )

    return collection.count()


def search_similar_chunks(
    query_embedding,
    top_k: int = 3,
) -> List[Dict]:
    """Retrieve the most relevant chunks for a query."""

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    collection = get_collection()

    total_records = collection.count()

    if total_records == 0:
        return []

    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=min(top_k, total_records),
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    matches = []

    for index, document in enumerate(results["documents"][0]):
        matches.append({
            "text": document,
            "metadata": results["metadatas"][0][index],
            "distance": results["distances"][0][index],
        })

    return matches
