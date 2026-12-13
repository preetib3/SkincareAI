
"""
SkincareAI - Recommendation Engine Tests

Tests:
1. Existing database recommendation smoke tests.
2. Strict and Expanded catalogue filtering.
3. Budget filtering.
4. Ingredient sensitivity filtering.
5. Incomplete ingredient list handling.
6. Preferred product type filtering.
7. Skin concern personalization.

Synthetic tests use mocked data and do not modify the real database
or the user's saved skin profile.
"""

import sys
import math
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from database.db import get_session
from database.models import User
from services import recommendation_service as rs


LIMIT = 10


# ---------------------------------------------------------
# TEST HELPERS
# ---------------------------------------------------------

passed = 0
failed = 0


def check(condition, message):
    global passed, failed

    if condition:
        print(f"PASS: {message}")
        passed += 1
    else:
        print(f"FAIL: {message}")
        failed += 1

    return condition


def get_product_identity(item):
    product_id = item.get("product_id")

    if product_id is not None:
        return ("id", product_id)

    return (
        "name",
        str(item.get("product_name", "")).strip().lower(),
        str(item.get("brand", "")).strip().lower(),
    )


# ---------------------------------------------------------
# SYNTHETIC TEST DATA
# ---------------------------------------------------------

def make_product(
    product_id,
    name,
    subcategory,
    description,
    price=400,
    currency_status="verified_inr",
    ingredients=None,
    complete=True,
):
    """
    Creates a product in the same nested structure
    returned by the product service.
    """

    ingredients = ingredients or []

    return {
        "product": {
            "id": product_id,
            "source_dataset": "test",
            "source_product_id": str(product_id),
            "product_name": name,
            "brand": "TestBrand",
            "category": "skincare",
            "subcategory": subcategory,
            "description": description,
            "original_price": price,
            "price_inr": price,
            "currency_status": currency_status,
            "size": None,
            "rating": None,
            "rating_count": None,
            "product_url": f"https://example.test/product/{product_id}",
            "raw_ingredients": ", ".join(
                item["original_name"] for item in ingredients
            ),
            "how_to_use": "",
            "country_of_origin": None,
            "has_complete_ingredient_list": complete,
        },
        "ingredients": ingredients,
    }


def make_profile(
    concerns=None,
    goals=None,
    sensitivities=None,
    preferences=None,
    budget_min=0,
    budget_max=None,
):
    return {
        "skin_type": ["oily"],
        "skin_concerns": concerns or [],
        "skincare_goals": goals or [],
        "ingredient_sensitivities": sensitivities or [],
        "preferred_product_types": preferences or [],
        "budget_min": budget_min,
        "budget_max": budget_max,
        "additional_preferences": "",
    }


# ---------------------------------------------------------
# TEST 1: EXISTING DATABASE SMOKE TESTS
# ---------------------------------------------------------

def test_real_database():
    print("\n" + "=" * 65)
    print("1. EXISTING DATABASE SMOKE TESTS")
    print("=" * 65)

    session = get_session()

    try:
        user = session.query(User).order_by(User.id).first()

        check(user is not None, "Registered user exists")

        if user is None:
            print("Skipping database recommendation tests.")
            return

        user_id = user.id
        print("Testing with User ID:", user_id)

        recommendations = rs.get_recommendations(
            user_id,
            limit=LIMIT
        )

        check(
            isinstance(recommendations, list),
            "Recommendation result is a list"
        )

        if not isinstance(recommendations, list):
            return

        check(
            len(recommendations) > 0,
            "At least one recommendation is returned"
        )

        check(
            len(recommendations) <= LIMIT,
            f"Result count does not exceed {LIMIT}"
        )

        identities = [
            get_product_identity(item)
            for item in recommendations
        ]

        check(
            len(identities) == len(set(identities)),
            "No duplicate products are returned"
        )

        valid_scores = True
        valid_names = True
        valid_reasons = True

        for item in recommendations:
            score = item.get("match_percentage")

            if not isinstance(score, (int, float)):
                valid_scores = False
                continue

            if not math.isfinite(score) or not 0 <= score <= 100:
                valid_scores = False

            if not item.get("product_name"):
                valid_names = False

            if not isinstance(item.get("reasons"), list):
                valid_reasons = False

        check(
            valid_scores,
            "All match percentages are valid (0–100)"
        )

        check(
            valid_names,
            "Every recommendation has a product name"
        )

        check(
            valid_reasons,
            "Every recommendation has a reasons list"
        )

        second_run = rs.get_recommendations(
            user_id,
            limit=LIMIT
        )

        first_order = [
            get_product_identity(item)
            for item in recommendations
        ]

        second_order = [
            get_product_identity(item)
            for item in second_run
        ]

        check(
            first_order == second_order,
            "Repeated calls return the same product order"
        )

        print("\nExisting database recommendations:")

        for index, item in enumerate(recommendations, start=1):
            print(f"\n{index}. {item.get('product_name')}")
            print("Brand:", item.get("brand"))
            print("Match:", item.get("match_percentage"), "%")

    finally:
        session.close()


# ---------------------------------------------------------
# TEST 2: STRICT AND EXPANDED CATALOGUE MODES
# ---------------------------------------------------------

def test_catalogue_modes():
    print("\n" + "=" * 65)
    print("2. CATALOGUE MODE AND BUDGET TESTS")
    print("=" * 65)

    verified_within_budget = {
        "currency_status": "verified_inr",
        "price_inr": 400,
    }

    verified_over_budget = {
        "currency_status": "verified_inr",
        "price_inr": 700,
    }

    unknown_currency = {
        "currency_status": "unknown",
        "price_inr": 400,
    }

    check(
        rs.matches_catalogue_mode(
            verified_within_budget, 0, 500, "strict"
        ),
        "Strict mode accepts verified INR price within budget"
    )

    check(
        not rs.matches_catalogue_mode(
            verified_over_budget, 0, 500, "strict"
        ),
        "Strict mode rejects verified INR price above budget"
    )

    check(
        not rs.matches_catalogue_mode(
            unknown_currency, 0, 500, "strict"
        ),
        "Strict mode rejects products with unknown currency"
    )

    check(
        rs.matches_catalogue_mode(
            unknown_currency, 0, 500, "expanded"
        ),
        "Expanded mode allows products with unknown currency"
    )


# ---------------------------------------------------------
# TEST 3: INGREDIENT SENSITIVITY FILTERING
# ---------------------------------------------------------

def test_sensitivity_filter():
    print("\n" + "=" * 65)
    print("3. INGREDIENT SENSITIVITY TESTS")
    print("=" * 65)

    fragrance_product = {
        "has_complete_ingredient_list": True,
        "raw_ingredients": "Water, Fragrance, Glycerin",
        "ingredients": [
            {
                "normalized_name": "fragrance",
                "original_name": "Fragrance",
            }
        ],
    }

    clean_product = {
        "has_complete_ingredient_list": True,
        "raw_ingredients": "Water, Glycerin",
        "ingredients": [
            {
                "normalized_name": "glycerin",
                "original_name": "Glycerin",
            }
        ],
    }

    incomplete_product = {
        "has_complete_ingredient_list": False,
        "raw_ingredients": "",
        "ingredients": [],
    }

    check(
        not rs.matches_sensitivities(
            fragrance_product, ["fragrance"]
        ),
        "Product containing declared sensitivity is excluded"
    )

    check(
        rs.matches_sensitivities(
            clean_product, ["fragrance"]
        ),
        "Complete product without declared sensitivity is allowed"
    )

    check(
        not rs.matches_sensitivities(
            incomplete_product, ["fragrance"]
        ),
        "Incomplete ingredient list is excluded when sensitivities exist"
    )


# ---------------------------------------------------------
# TEST 4: PRODUCT PREFERENCE FILTERING
# ---------------------------------------------------------

def test_product_preferences():
    print("\n" + "=" * 65)
    print("4. PRODUCT PREFERENCE TESTS")
    print("=" * 65)

    cleanser = {
        "product_name": "Gentle Daily Face Cleanser",
        "subcategory": "cleanser",
    }

    serum = {
        "product_name": "Hydrating Face Serum",
        "subcategory": "serum",
    }

    check(
        rs.matches_product_preferences(
            cleanser, ["cleanser"]
        ),
        "Preferred cleanser product type is accepted"
    )

    check(
        not rs.matches_product_preferences(
            serum, ["cleanser"]
        ),
        "Non-preferred serum product type is rejected"
    )


# ---------------------------------------------------------
# TEST 5: SKIN CONCERN PERSONALIZATION
# ---------------------------------------------------------

def test_skin_personalization():
    print("\n" + "=" * 65)
    print("5. SKIN CONCERN PERSONALIZATION TESTS")
    print("=" * 65)

    acne_product = make_product(
        901,
        "Acne Care Face Serum",
        "serum",
        "Face serum for acne, blemishes and breakouts.",
        ingredients=[
            {
                "normalized_name": "niacinamide",
                "original_name": "Niacinamide",
            }
        ],
    )

    hydration_product = make_product(
        902,
        "Hydrating Face Serum",
        "serum",
        "Hydrating face serum for dry skin and moisture.",
        ingredients=[
            {
                "normalized_name": "glycerin",
                "original_name": "Glycerin",
            }
        ],
    )

    products = [acne_product, hydration_product]

    acne_profile = make_profile(
        concerns=["acne"]
    )

    hydration_profile = make_profile(
        concerns=["dryness"]
    )

    # First run: acne concern
    with patch(
        "services.recommendation_service.get_profile",
        return_value=acne_profile
    ), patch(
        "services.recommendation_service.get_products_with_ingredient_details",
        return_value=products
    ):
        acne_results = rs.get_recommendations(
            user_id=999,
            limit=10
        )

    acne_ids = [
        item.get("product_id") for item in acne_results
    ]

    check(
        901 in acne_ids,
        "Acne profile receives the acne-related product"
    )

    # Second run: dryness concern
    with patch(
        "services.recommendation_service.get_profile",
        return_value=hydration_profile
    ), patch(
        "services.recommendation_service.get_products_with_ingredient_details",
        return_value=products
    ):
        hydration_results = rs.get_recommendations(
            user_id=999,
            limit=10
        )

    hydration_ids = [
        item.get("product_id") for item in hydration_results
    ]

    check(
        902 in hydration_ids,
        "Dryness profile receives the hydration-related product"
    )

    check(
        acne_ids != hydration_ids,
        "Changing the skin concern changes recommendation results"
    )


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():
    global passed, failed

    print("=" * 65)
    print("SKINCAREAI - EXTENDED RECOMMENDATION TEST SUITE")
    print("=" * 65)

    test_real_database()
    test_catalogue_modes()
    test_sensitivity_filter()
    test_product_preferences()
    test_skin_personalization()

    print("\n" + "=" * 65)
    print("FINAL TEST SUMMARY")
    print("=" * 65)

    print("Passed:", passed)
    print("Failed:", failed)
    print("Total:", passed + failed)

    if failed == 0:
        print("\nALL TESTS PASSED")
    else:
        print("\nSOME TESTS FAILED")
        print("Review the failing test messages before proceeding.")


if __name__ == "__main__":
    main()
    raise SystemExit(0 if failed == 0 else 1)
