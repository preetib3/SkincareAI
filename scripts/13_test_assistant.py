
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from rag.assistant import generate_answer


def main():
    questions = [
        "What is the skin barrier?",
        "What are the basic morning skincare steps?",
        "How can I protect my skin from sunlight?",
    ]

    print("\n=== SKINCARE AI ASSISTANT TEST ===")

    for question in questions:
        print("\n" + "=" * 60)
        print("QUESTION:", question)

        try:
            result = generate_answer(question)

            print("\nANSWER:")
            print(result["answer"])

            print("\nSOURCES:")
            for source in result["sources"]:
                print("-", source)

            print("\nRetrieved chunks:", result["retrieved_chunks"])

        except Exception as exc:
            print("\nERROR:", str(exc))


if __name__ == "__main__":
    main()
