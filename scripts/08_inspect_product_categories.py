
"""
Inspect product categories and facial skincare classification.
SkincareAI
"""

import sys
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.product_service import get_all_products
from services.recommendation_service import (
    get_display_product_type,
    is_facial_skincare_product,
)


def main():

    products = get_all_products()

    print("=" * 90)
    print("SKINCAREAI - PRODUCT CATEGORY INSPECTION")
    print("=" * 90)

    category_counts = Counter()
    display_type_counts = Counter()

    included_products = []
    excluded_products = []

    for product in products:

        subcategory = str(
            product.subcategory or "None"
        )

        display_type = get_display_product_type(product)

        is_facial = is_facial_skincare_product(product)

        category_counts[subcategory] += 1

        display_type_counts[
            display_type or "Unclassified"
        ] += 1

        if is_facial:
            included_products.append(product)
        else:
            excluded_products.append(product)

    # -------------------------------------------------
    # DATABASE CATEGORY SUMMARY
    # -------------------------------------------------

    print("\n1. DATABASE SUBCATEGORY COUNTS")

    for category, count in category_counts.most_common():

        print(f"{category:20} | {count}")

    # -------------------------------------------------
    # DISPLAY TYPE SUMMARY
    # -------------------------------------------------

    print("\n2. RECOMMENDATION ENGINE CLASSIFICATION")

    for category, count in display_type_counts.most_common():

        print(f"{category:20} | {count}")

    # -------------------------------------------------
    # FACIAL PRODUCT SUMMARY
    # -------------------------------------------------

    print("\n3. FACIAL SKINCARE FILTER")

    print(f"Total products: {len(products)}")
    print(f"Included products: {len(included_products)}")
    print(f"Excluded products: {len(excluded_products)}")

    # -------------------------------------------------
    # EXCLUDED PRODUCT INSPECTION
    # -------------------------------------------------

    print("\n4. EXCLUDED PRODUCTS - SAMPLE")

    for product in excluded_products[:50]:

        print(
            f"{product.subcategory or 'None':15} | "
            f"{product.product_name} | "
            f"{product.brand}"
        )

    # -------------------------------------------------
    # INCLUDED PRODUCT INSPECTION
    # -------------------------------------------------

    print("\n5. INCLUDED PRODUCTS - SAMPLE")

    for product in included_products[:50]:

        print(
            f"{get_display_product_type(product):15} | "
            f"{product.product_name} | "
            f"{product.brand}"
        )

    print("\nInspection completed.")


if __name__ == "__main__":
    main()
