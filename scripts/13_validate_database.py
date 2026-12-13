
"""
SkincareAI - Database Integrity Validation
Read-only checks. Does not modify database records.
"""

import sys
from pathlib import Path
from sqlalchemy import func, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from database.db import get_session, init_db
from database.models import (
    User,
    Product,
    Ingredient,
    ProductIngredient,
    SkinProfile,
)

results = []

def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    results.append((name, status))
    print(f"[{status}] {name}")
    if detail:
        print(f"       {detail}")


def main():
    print("=" * 65)
    print("SKINCAREAI DATABASE INTEGRITY VALIDATION")
    print("=" * 65)

    init_db()
    session = get_session()

    try:
        # 1. Table counts
        user_count = session.query(User).count()
        product_count = session.query(Product).count()
        ingredient_count = session.query(Ingredient).count()
        link_count = session.query(ProductIngredient).count()
        profile_count = session.query(SkinProfile).count()

        print("\n1. TABLE COUNTS")
        print(f"Users:              {user_count}")
        print(f"Products:           {product_count}")
        print(f"Ingredients:        {ingredient_count}")
        print(f"Product links:      {link_count}")
        print(f"Skin profiles:      {profile_count}")

        check("Users table readable", user_count >= 0)
        check("Products table readable", product_count > 0)
        check("Ingredients table readable", ingredient_count > 0)
        check("Product links table readable", link_count > 0)

        # 2. Required fields
        print("\n2. REQUIRED FIELD VALIDATION")

        empty_names = session.query(Product).filter(
            (Product.product_name == None) |
            (func.trim(Product.product_name) == "")
        ).count()

        empty_normalized = session.query(Ingredient).filter(
            (Ingredient.normalized_name == None) |
            (func.trim(Ingredient.normalized_name) == "")
        ).count()

        empty_original = session.query(ProductIngredient).filter(
            (ProductIngredient.original_name == None) |
            (func.trim(ProductIngredient.original_name) == "")
        ).count()

        check("Product names populated", empty_names == 0,
              f"Empty names: {empty_names}")
        check("Ingredient normalized names populated",
              empty_normalized == 0,
              f"Empty names: {empty_normalized}")
        check("Product ingredient original names populated",
              empty_original == 0,
              f"Empty names: {empty_original}")

        # 3. Duplicate validation
        print("\n3. DUPLICATE VALIDATION")

        duplicate_products = session.execute(text("""
            SELECT COUNT(*) FROM (
                SELECT source_dataset, source_product_id
                FROM products
                GROUP BY source_dataset, source_product_id
                HAVING COUNT(*) > 1
            )
        """)).scalar()

        duplicate_ingredients = session.execute(text("""
            SELECT COUNT(*) FROM (
                SELECT normalized_name
                FROM ingredients
                GROUP BY normalized_name
                HAVING COUNT(*) > 1
            )
        """)).scalar()

        duplicate_links = session.execute(text("""
            SELECT COUNT(*) FROM (
                SELECT product_id, ingredient_id, original_name
                FROM product_ingredients
                GROUP BY product_id, ingredient_id, original_name
                HAVING COUNT(*) > 1
            )
        """)).scalar()

        check("No duplicate product source keys",
              duplicate_products == 0,
              f"Duplicates: {duplicate_products}")
        check("No duplicate normalized ingredients",
              duplicate_ingredients == 0,
              f"Duplicates: {duplicate_ingredients}")
        check("No duplicate product-ingredient links",
              duplicate_links == 0,
              f"Duplicates: {duplicate_links}")

        # 4. Foreign key validation
        print("\n4. FOREIGN KEY VALIDATION")

        broken_products = session.query(ProductIngredient).filter(
            ~ProductIngredient.product_id.in_(
                session.query(Product.id)
            )
        ).count()

        broken_ingredients = session.query(ProductIngredient).filter(
            ~ProductIngredient.ingredient_id.in_(
                session.query(Ingredient.id)
            )
        ).count()

        broken_profiles = session.query(SkinProfile).filter(
            ~SkinProfile.user_id.in_(
                session.query(User.id)
            )
        ).count()

        check("ProductIngredient product references valid",
              broken_products == 0,
              f"Broken references: {broken_products}")
        check("ProductIngredient ingredient references valid",
              broken_ingredients == 0,
              f"Broken references: {broken_ingredients}")
        check("SkinProfile user references valid",
              broken_profiles == 0,
              f"Broken references: {broken_profiles}")

        # 5. Catalogue field validation
        print("\n5. CATALOGUE FIELD VALIDATION")

        invalid_prices = session.query(Product).filter(
            Product.price_inr < 0
        ).count()

        invalid_ratings = session.query(Product).filter(
            (Product.rating < 0) | (Product.rating > 5)
        ).count()

        invalid_status = session.query(Product).filter(
            ~Product.currency_status.in_(
                ["verified_inr", "unknown"]
            )
        ).count()

        invalid_match_status = session.query(
            ProductIngredient
        ).filter(
            ~ProductIngredient.match_status.in_(
                ["exact", "synonym", "unmatched"]
            )
        ).count()

        check("No negative INR prices", invalid_prices == 0,
              f"Invalid prices: {invalid_prices}")
        check("Ratings within 0–5", invalid_ratings == 0,
              f"Invalid ratings: {invalid_ratings}")
        check("Currency status values valid", invalid_status == 0,
              f"Invalid statuses: {invalid_status}")
        check("Ingredient match status values valid",
              invalid_match_status == 0,
              f"Invalid statuses: {invalid_match_status}")

        # 6. SQLite foreign key configuration
        print("\n6. SQLITE CONFIGURATION")

        foreign_keys = session.execute(
            text("PRAGMA foreign_keys")
        ).scalar()

        check("SQLite foreign keys enabled",
              foreign_keys == 1,
              f"PRAGMA foreign_keys = {foreign_keys}")

        fk_errors = session.execute(
            text("PRAGMA foreign_key_check")
        ).fetchall()

        check("SQLite foreign key check clean",
              len(fk_errors) == 0,
              f"Violations: {len(fk_errors)}")

    finally:
        session.close()

    # Final report
    passed = sum(status == "PASS" for _, status in results)
    failed = sum(status == "FAIL" for _, status in results)

    print("\n" + "=" * 65)
    print("FINAL DATABASE VALIDATION REPORT")
    print("=" * 65)

    for name, status in results:
        print(f"{name:<48} {status}")

    print("-" * 65)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {len(results)}")
    print("=" * 65)

    if failed:
        print("DATABASE VALIDATION NEEDS ATTENTION.")
        sys.exit(1)

    print("ALL DATABASE INTEGRITY CHECKS PASSED!")


if __name__ == "__main__":
    main()
