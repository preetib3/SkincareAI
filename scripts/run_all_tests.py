
"""
SkincareAI - Master Test Runner
Runs all existing automated test scripts.
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

TEST_SCRIPTS = [
    "04_test_phase2.py",
    "06_test_profile_service.py",
    "07_test_recommendations.py",
    "09_test_loader.py",
    "10_test_chunker.py",
    "11_test_embedder.py",
    "12_test_vector_store.py",
]

def main():
    results = []

    print("=" * 65)
    print("             SKINCAREAI COMPLETE TEST SUITE")
    print("=" * 65)

    for script_name in TEST_SCRIPTS:
        script_path = SCRIPTS_DIR / script_name

        print(f"\n{'-' * 65}")
        print(f"Running: {script_name}")
        print("-" * 65)

        if not script_path.exists():
            print("NOT FOUND")
            results.append((script_name, "NOT FOUND"))
            continue

        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(PROJECT_ROOT),
                check=False,
            )

            status = "PASS" if result.returncode == 0 else "FAIL"

        except Exception as error:
            print(f"Execution error: {error}")
            status = "ERROR"

        results.append((script_name, status))

    print("\n" + "=" * 65)
    print("                 FINAL TEST REPORT")
    print("=" * 65)

    for name, status in results:
        print(f"{name:<35} {status}")

    passed = sum(status == "PASS" for _, status in results)
    failed = sum(status == "FAIL" for _, status in results)
    errors = sum(status == "ERROR" for _, status in results)
    missing = sum(status == "NOT FOUND" for _, status in results)

    print("-" * 65)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Errors: {errors}")
    print(f"Missing: {missing}")
    print(f"Total:  {len(results)}")
    print("=" * 65)

    if failed or errors or missing:
        sys.exit(1)

    print("\nALL AVAILABLE AUTOMATED TESTS PASSED!")

if __name__ == "__main__":
    main()
