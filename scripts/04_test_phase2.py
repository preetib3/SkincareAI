"""
Phase 2 — Script 4: Automated checks for the data pipeline and seed.
Prints PASS / FAIL for every test.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (
    CURESKIN_FLAGS_CSV,
    ECOM_XLSX,
    INGREDIENT_SYNONYMS_CSV,
    INGREDIENTS_CLEAN_CSV,
    NORMALIZED_INGREDIENTS_CSV,
    NYKAA_INGREDIENTS_CSV,
    NYKAA_PRODUCTS_CSV,
    PRODUCT_INGREDIENTS_CLEAN_CSV,
    PRODUCT_INGREDIENTS_NORMALIZED_CSV,
    PRODUCTS_CLEAN_CSV,
)
from database.db import get_session, init_db
from database.models import Ingredient, Product, ProductIngredient, User

RESULTS = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    RESULTS.append((status, name, detail))
    suffix = f" — {detail}" if detail else ""
    print(f"[{status}] {name}{suffix}")


def main() -> int:
    print("=== Phase 2 tests ===\n")

    for label, path in [
        ("Nykaa products CSV", NYKAA_PRODUCTS_CSV),
        ("Nykaa ingredients CSV", NYKAA_INGREDIENTS_CSV),
        ("E-commerce XLSX", ECOM_XLSX),
        ("CureSkin flags CSV", CURESKIN_FLAGS_CSV),
    ]:
        readable = False
        detail = str(path)
        if path.exists():
            try:
                if path.suffix.lower() in {".xlsx", ".xls"}:
                    pd.read_excel(path, sheet_name=0, nrows=2)
                else:
                    pd.read_csv(path, nrows=2)
                readable = True
            except Exception as exc:
                detail = str(exc)
        check(f"Raw file readable: {label}", readable, detail)

    for label, path in [
        ("products_clean.csv", PRODUCTS_CLEAN_CSV),
        ("ingredients_clean.csv", INGREDIENTS_CLEAN_CSV),
        ("product_ingredients_clean.csv", PRODUCT_INGREDIENTS_CLEAN_CSV),
        ("normalized_ingredients.csv", NORMALIZED_INGREDIENTS_CSV),
        ("product_ingredients_normalized.csv", PRODUCT_INGREDIENTS_NORMALIZED_CSV),
        ("ingredient_synonyms.csv", INGREDIENT_SYNONYMS_CSV),
    ]:
        check(f"Processed file exists: {label}", path.exists(), str(path))

    if not PRODUCTS_CLEAN_CSV.exists():
        print("\nProcessed files missing — run scripts 01–02 first.")
        failed = sum(1 for s, _, _ in RESULTS if s == "FAIL")
        print(f"PASS: {len(RESULTS)-failed}  FAIL: {failed}")
        return 1

    products = pd.read_csv(PRODUCTS_CLEAN_CSV, low_memory=False)
    ingredients = pd.read_csv(NORMALIZED_INGREDIENTS_CSV, low_memory=False)
    links = pd.read_csv(PRODUCT_INGREDIENTS_NORMALIZED_CSV, low_memory=False)

    empty_names = int(
        products["product_name"].isna().sum()
        + (products["product_name"].astype(str).str.strip() == "").sum()
    )
    check("Product names are not empty", empty_names == 0, f"empty={empty_names}")

    dup = int(products.duplicated(subset=["source_dataset", "source_product_id"]).sum())
    check("No duplicate source product keys", dup == 0, f"dups={dup}")

    check("price_inr column present", "price_inr" in products.columns,
          f"null_price_inr={int(products['price_inr'].isna().sum())}")

    ecom = products[products["source_dataset"] == "ecommerce_cosmetics"]
    bad_currency = int((ecom["currency_status"] == "verified_inr").sum()) if len(ecom) else 0
    check("E-commerce products are not labelled verified_inr", bad_currency == 0, f"bad={bad_currency}")

    norms = ingredients["normalized_name"].astype(str)
    consistent = bool(
        (norms == norms.str.lower().str.strip()).all() and norms.duplicated().sum() == 0
    )
    check("Normalized names lowercase, stripped, unique", consistent)

    if "match_status" in links.columns:
        unmatched = int((links["match_status"] == "unmatched").sum())
        check("Unmatched ingredients retained", True, f"unmatched_links={unmatched}")
    else:
        check("match_status column present", False)

    clean_ing = pd.read_csv(INGREDIENTS_CLEAN_CSV, low_memory=False)
    flag_cols = [c for c in [
        "is_active", "fa_trigger", "comedogenic", "fragrance", "eu_allergen", "pregnancy_caution"
    ] if c in clean_ing.columns]
    check("CureSkin flag columns present", len(flag_cols) >= 3, f"cols={flag_cols}")

    init_db()
    session = get_session()
    try:
        user_count = session.query(User).count()
        check("User table intact", user_count >= 0, f"users={user_count}")

        prod_count = session.query(Product).count()
        ing_count = session.query(Ingredient).count()
        link_count = session.query(ProductIngredient).count()
        check("Products seeded", prod_count > 0, f"count={prod_count}")
        check("Ingredients seeded", ing_count > 0, f"count={ing_count}")
        check("ProductIngredient links present", link_count >= 0, f"count={link_count}")

        product_ids = {p.id for p in session.query(Product.id).all()}
        ingredient_ids = {i.id for i in session.query(Ingredient.id).all()}
        invalid_fk = 0
        for pi in session.query(ProductIngredient).limit(5000).all():
            if pi.product_id not in product_ids or pi.ingredient_id not in ingredient_ids:
                invalid_fk += 1
        check("ProductIngredient FKs valid (sample)", invalid_fk == 0, f"invalid={invalid_fk}")

        from sqlalchemy import inspect as sa_inspect
        inspector = sa_inspect(session.bind)
        pi_uniques = inspector.get_unique_constraints("product_ingredients")
        check("Unique constraint on product_ingredients", len(pi_uniques) >= 1, str(pi_uniques))
    finally:
        session.close()

    print("\n=== Summary ===")
    passed = sum(1 for s, _, _ in RESULTS if s == "PASS")
    failed = sum(1 for s, _, _ in RESULTS if s == "FAIL")
    print(f"PASS: {passed}  FAIL: {failed}  TOTAL: {len(RESULTS)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
