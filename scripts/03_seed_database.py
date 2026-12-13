"""
Phase 2 — Script 3: Seed SQLite with cleaned / normalized catalogue data.

Safe to re-run (idempotent):
- Does not drop or recreate the database.
- Does not touch the users table.
- Skips existing products, ingredients, and links.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (
    NORMALIZED_INGREDIENTS_CSV,
    PRODUCT_INGREDIENTS_NORMALIZED_CSV,
    PRODUCTS_CLEAN_CSV,
)
from database.db import get_session, init_db
from database.models import Ingredient, Product, ProductIngredient, User


def _none_if_na(value):
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def seed_ingredients(session) -> dict:
    path = NORMALIZED_INGREDIENTS_CSV
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run 02_normalize_ingredients.py first.")

    df = pd.read_csv(path, low_memory=False)
    inserted = skipped = failed = 0
    existing = {row.normalized_name for row in session.query(Ingredient.normalized_name).all()}

    for _, r in df.iterrows():
        norm = _none_if_na(r.get("normalized_name"))
        if not norm:
            failed += 1
            continue
        norm = str(norm).strip()
        if norm in existing:
            skipped += 1
            continue
        try:
            session.add(Ingredient(
                inci_name=_none_if_na(r.get("inci_name")),
                display_name=_none_if_na(r.get("display_name")),
                normalized_name=norm,
                function=_none_if_na(r.get("function")),
                is_active=_none_if_na(r.get("is_active")),
                fa_trigger=_none_if_na(r.get("fa_trigger")),
                comedogenic=_none_if_na(r.get("comedogenic")),
                fragrance=_none_if_na(r.get("fragrance")),
                eu_allergen=_none_if_na(r.get("eu_allergen")),
                alcohol_type=_none_if_na(r.get("alcohol_type")),
                pregnancy_caution=_none_if_na(r.get("pregnancy_caution")),
                product_count=_none_if_na(r.get("product_count")),
                source_dataset=_none_if_na(r.get("source_dataset")),
            ))
            existing.add(norm)
            inserted += 1
        except Exception:
            failed += 1

    session.flush()
    return {"inserted": inserted, "skipped": skipped, "failed": failed}


def seed_products(session) -> dict:
    path = PRODUCTS_CLEAN_CSV
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run 01_download_and_clean.py first.")

    df = pd.read_csv(path, low_memory=False)
    inserted = skipped = failed = 0
    existing = {
        (row.source_dataset, row.source_product_id)
        for row in session.query(Product.source_dataset, Product.source_product_id).all()
    }

    for _, r in df.iterrows():
        src = _none_if_na(r.get("source_dataset"))
        sid = _none_if_na(r.get("source_product_id"))
        name = _none_if_na(r.get("product_name"))
        if not src or not sid or not name:
            failed += 1
            continue
        key = (str(src), str(sid))
        if key in existing:
            skipped += 1
            continue
        try:
            session.add(Product(
                source_dataset=str(src),
                source_product_id=str(sid),
                product_name=str(name),
                brand=_none_if_na(r.get("brand")),
                category=_none_if_na(r.get("category")),
                subcategory=_none_if_na(r.get("subcategory")),
                description=_none_if_na(r.get("description")),
                original_price=_none_if_na(r.get("original_price")),
                price_inr=_none_if_na(r.get("price_inr")),
                currency_status=str(_none_if_na(r.get("currency_status")) or "unknown"),
                size=_none_if_na(r.get("size")),
                rating=_none_if_na(r.get("rating")),
                rating_count=_none_if_na(r.get("rating_count")),
                product_url=_none_if_na(r.get("product_url")),
                raw_ingredients=_none_if_na(r.get("raw_ingredients")),
                how_to_use=_none_if_na(r.get("how_to_use")),
                country_of_origin=_none_if_na(r.get("country_of_origin")),
                has_complete_ingredient_list=bool(_none_if_na(r.get("has_complete_ingredient_list"))),
            ))
            existing.add(key)
            inserted += 1
        except Exception:
            failed += 1

    session.flush()
    return {"inserted": inserted, "skipped": skipped, "failed": failed}


def seed_product_ingredients(session) -> dict:
    path = PRODUCT_INGREDIENTS_NORMALIZED_CSV
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run 02_normalize_ingredients.py first.")

    df = pd.read_csv(path, low_memory=False)
    inserted = skipped = failed = 0

    product_map = {
        (p.source_dataset, p.source_product_id): p.id
        for p in session.query(Product.id, Product.source_dataset, Product.source_product_id).all()
    }
    ingredient_map = {
        i.normalized_name: i.id
        for i in session.query(Ingredient.id, Ingredient.normalized_name).all()
    }
    existing_links = {
        (pi.product_id, pi.ingredient_id, pi.original_name)
        for pi in session.query(
            ProductIngredient.product_id,
            ProductIngredient.ingredient_id,
            ProductIngredient.original_name,
        ).all()
    }

    for _, r in df.iterrows():
        src = _none_if_na(r.get("source_dataset"))
        sid = _none_if_na(r.get("source_product_id"))
        original = _none_if_na(r.get("original_name"))
        norm = _none_if_na(r.get("normalized_name"))
        if not src or not sid or not original or not norm:
            failed += 1
            continue

        product_id = product_map.get((str(src), str(sid)))
        ingredient_id = ingredient_map.get(str(norm))
        if product_id is None or ingredient_id is None:
            failed += 1
            continue

        key = (product_id, ingredient_id, str(original))
        if key in existing_links:
            skipped += 1
            continue

        try:
            session.add(ProductIngredient(
                product_id=product_id,
                ingredient_id=ingredient_id,
                original_name=str(original),
                ingredient_position=_none_if_na(r.get("ingredient_position")),
                match_status=str(_none_if_na(r.get("match_status")) or "unmatched"),
            ))
            existing_links.add(key)
            inserted += 1
        except Exception:
            failed += 1

    session.flush()
    return {"inserted": inserted, "skipped": skipped, "failed": failed}


def main() -> int:
    print("Ensuring schema exists (create missing tables only)...")
    init_db()

    session = get_session()
    user_count_before = session.query(User).count()
    print(f"Existing users (must remain): {user_count_before}")

    try:
        print("Seeding ingredients...")
        ing_stats = seed_ingredients(session)
        print(f"  ingredients: {ing_stats}")

        print("Seeding products...")
        prod_stats = seed_products(session)
        print(f"  products: {prod_stats}")

        print("Seeding product-ingredient links...")
        link_stats = seed_product_ingredients(session)
        print(f"  links: {link_stats}")

        session.commit()
        print("Commit successful.")
    except Exception as exc:
        session.rollback()
        print(f"ERROR — rolled back: {exc}")
        return 1
    finally:
        user_count_after = session.query(User).count()
        print(f"Users after seed: {user_count_after}")
        if user_count_after != user_count_before:
            print("WARNING: User count changed — investigate immediately.")
        session.close()

    print("Seed complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
