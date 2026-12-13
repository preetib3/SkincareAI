
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (
    PRODUCTS_CLEAN_CSV,
    NORMALIZED_INGREDIENTS_CSV,
    PRODUCT_INGREDIENTS_NORMALIZED_CSV,
)
from database.db import get_session, init_db
from database.models import Product, User

# Import the existing, tested seeding functions.
seed_path = ROOT / "scripts" / "03_seed_database.py"
spec = importlib.util.spec_from_file_location("seed_database", seed_path)
seed_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed_module)


def main():
    backup = ROOT / "data" / "skincare_before_id_fix.db"

    if not backup.exists():
        raise FileNotFoundError("Database backup not found. Refresh cancelled.")

    for path in (
        PRODUCTS_CLEAN_CSV,
        NORMALIZED_INGREDIENTS_CSV,
        PRODUCT_INGREDIENTS_NORMALIZED_CSV,
    ):
        if not path.exists():
            raise FileNotFoundError(f"Required processed file missing: {path}")

    products_df = pd.read_csv(PRODUCTS_CLEAN_CSV, low_memory=False)

    duplicates = products_df.duplicated(
        ["source_dataset", "source_product_id"]
    ).sum()

    if duplicates:
        raise ValueError(
            f"Found {duplicates} duplicate product keys. Refresh cancelled."
        )

    expected_ecommerce = int(
        (products_df["source_dataset"] == "ecommerce_cosmetics").sum()
    )

    session = get_session()

    try:
        users_before = session.query(User).count()
        print("Users before refresh:", users_before)

        old_products = (
            session.query(Product)
            .filter(Product.source_dataset == "ecommerce_cosmetics")
            .all()
        )

        print("Old e-commerce products:", len(old_products))

        # ORM deletion also removes associated product-ingredient links.
        for product in old_products:
            session.delete(product)

        session.flush()
        print("Old e-commerce catalogue removed inside transaction.")

        print("Seeding ingredients...")
        print(seed_module.seed_ingredients(session))

        print("Seeding all products...")
        print(seed_module.seed_products(session))

        print("Seeding product-ingredient links...")
        print(seed_module.seed_product_ingredients(session))

        users_after = session.query(User).count()
        ecommerce_after = (
            session.query(Product)
            .filter(Product.source_dataset == "ecommerce_cosmetics")
            .count()
        )
        nykaa_after = (
            session.query(Product)
            .filter(Product.source_dataset == "nykaa")
            .count()
        )

        if users_after != users_before:
            raise RuntimeError("User count changed. Refresh cancelled.")

        if ecommerce_after != expected_ecommerce:
            raise RuntimeError(
                f"E-commerce count mismatch: expected {expected_ecommerce}, "
                f"got {ecommerce_after}"
            )

        if nykaa_after != 100:
            raise RuntimeError(
                f"Nykaa count mismatch: expected 100, got {nykaa_after}"
            )

        session.commit()

        print("\nREFRESH SUCCESSFUL")
        print("Users:", users_after)
        print("E-commerce products:", ecommerce_after)
        print("Nykaa products:", nykaa_after)
        print("Total products:", session.query(Product).count())

    except Exception as exc:
        session.rollback()
        print("\nREFRESH FAILED — transaction rolled back.")
        print("Reason:", exc)
        return 1

    finally:
        session.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
