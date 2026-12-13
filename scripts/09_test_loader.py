
import sys
from pathlib import Path

# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from rag.loader import load_documents


def main():
    documents = load_documents()

    print("\n=== DOCUMENT LOADER TEST ===")
    print(f"Documents loaded: {len(documents)}")

    for index, document in enumerate(documents, start=1):
        print(f"\nDocument {index}")
        print(f"Source: {document['metadata']['source']}")
        print(f"Type: {document['metadata']['file_type']}")
        print(f"Characters: {len(document['text'])}")
        print(f"Preview: {document['text'][:200]}")


if __name__ == "__main__":
    main()
