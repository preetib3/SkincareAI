
"""Test profile service using a temporary SQLite database."""

import sys
from pathlib import Path

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
import os
import tempfile

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from database.models import Base, User
import services.profile_service as profile_service


# Create a separate temporary database.
temp_file = tempfile.NamedTemporaryFile(
    suffix=".db",
    delete=False,
)
temp_db_path = temp_file.name
temp_file.close()

test_engine = create_engine(
    f"sqlite:///{temp_db_path}",
    connect_args={"check_same_thread": False},
)


@event.listens_for(test_engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestSession = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def get_test_session():
    return TestSession()


def run_test(name, test_function):
    try:
        test_function()
        print(f"PASS: {name}")
        return True
    except Exception as exc:
        print(f"FAIL: {name} - {exc}")
        return False


def main():
    # Create all project tables in the temporary database.
    Base.metadata.create_all(bind=test_engine)

    # Make the profile service use the temporary database.
    profile_service.get_session = get_test_session

    session = get_test_session()

    try:
        # Create a test user only in the temporary database.
        test_user = User(
            full_name="Profile Test User",
            email="profile_test@example.com",
            password_hash="temporary_test_hash",
        )
        session.add(test_user)
        session.commit()
        test_user_id = test_user.id
    finally:
        session.close()

    test_profile = {
        "skin_type": "combination",
        "skin_concerns": ["acne", "dryness"],
        "ingredient_sensitivities": ["Example Ingredient"],
        "skincare_goals": ["hydration"],
        "preferred_product_types": ["cleanser", "moisturizer"],
        "budget_min": 100.0,
        "budget_max": 1000.0,
        "additional_preferences": "Test preferences",
    }

    created_profile = {}

    def test_create():
        result = profile_service.create_profile(
            test_user_id,
            test_profile,
        )
        assert result["skin_type"] == "combination"
        assert result["id"] is not None
        created_profile["data"] = result

    def test_get():
        result = profile_service.get_profile(test_user_id)
        assert result is not None
        assert result["skin_concerns"] == ["acne", "dryness"]

    def test_duplicate():
        try:
            profile_service.create_profile(test_user_id, test_profile)
        except ValueError:
            return
        raise AssertionError("Duplicate profile was accepted.")

    def test_invalid_skin_type():
        invalid = dict(test_profile)
        invalid["skin_type"] = "invalid_type"

        try:
            profile_service.create_profile(test_user_id, invalid)
        except ValueError:
            return
        raise AssertionError("Invalid skin type was accepted.")

    def test_invalid_budget():
        invalid = dict(test_profile)
        invalid["budget_min"] = -100

        try:
            profile_service.create_profile(test_user_id, invalid)
        except ValueError:
            return
        raise AssertionError("Negative budget was accepted.")

    def test_budget_order():
        invalid = dict(test_profile)
        invalid["budget_min"] = 2000
        invalid["budget_max"] = 1000

        try:
            profile_service.create_profile(test_user_id, invalid)
        except ValueError:
            return
        raise AssertionError("Invalid budget range was accepted.")

    def test_partial_update():
        result = profile_service.update_profile(
            test_user_id,
            {"skin_type": "dry"},
        )

        assert result["skin_type"] == "dry"
        assert result["skin_concerns"] == ["acne", "dryness"]
        assert result["ingredient_sensitivities"] == [
            "example ingredient"
        ]

    def test_case_insensitive_deduplication():
        invalid = dict(test_profile)
        invalid["ingredient_sensitivities"] = [
            "Niacinamide",
            " niacinamide ",
            "NIACINAMIDE",
        ]

        result = profile_service._validate_profile(invalid)
        import json
        assert json.loads(result["ingredient_sensitivities"]) == [
            "niacinamide"
        ]

    def test_corrupted_json():
        session = get_test_session()
        try:
            from database.models import SkinProfile

            profile = (
                session.query(SkinProfile)
                .filter_by(user_id=test_user_id)
                .first()
            )
            profile.skin_concerns = "not-valid-json"
            session.commit()
        finally:
            session.close()

        result = profile_service.get_profile(test_user_id)
        assert result["skin_concerns"] == []

    def test_summary():
        result = profile_service.get_profile_summary(test_user_id)
        assert result is not None
        assert "skin_type" in result
        assert "ingredient_sensitivities" in result
        assert "additional_preferences" not in result

    def test_delete():
        result = profile_service.delete_profile(test_user_id)
        assert result is True
        assert profile_service.get_profile(test_user_id) is None

    tests = [
        ("Create profile", test_create),
        ("Retrieve profile", test_get),
        ("Prevent duplicate profile", test_duplicate),
        ("Reject invalid skin type", test_invalid_skin_type),
        ("Reject negative budget", test_invalid_budget),
        ("Reject invalid budget range", test_budget_order),
        ("Preserve fields during partial update", test_partial_update),
        ("Normalize and deduplicate sensitivities", test_case_insensitive_deduplication),
        ("Handle corrupted JSON safely", test_corrupted_json),
        ("Generate profile summary", test_summary),
        ("Delete profile", test_delete),
    ]

    passed = 0
    failed = 0

    try:
        print("\n=== PROFILE SERVICE TESTS ===\n")

        for name, test_function in tests:
            if run_test(name, test_function):
                passed += 1
            else:
                failed += 1

        print("\n=== TEST SUMMARY ===")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total:  {passed + failed}")

    finally:
        test_engine.dispose()

        if os.path.exists(temp_db_path):
            os.remove(temp_db_path)


if __name__ == "__main__":
    main()
