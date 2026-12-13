
"""
Product retrieval and filtering services for SkincareAI.
"""

import logging

from sqlalchemy import or_

from database.db import get_session
from database.models import Product, ProductIngredient, Ingredient

logger = logging.getLogger(__name__)


def get_all_products():
    """Return all products from the database."""
    session = get_session()

    try:
        return session.query(Product).order_by(Product.product_name).all()
    finally:
        session.close()


def get_product_by_id(product_id):
    """Retrieve one product using its database ID."""
    session = get_session()

    try:
        return session.query(Product).filter(
            Product.id == product_id
        ).first()
    finally:
        session.close()


def get_product_ingredients(product_id):
    """Return normalized ingredient names for a product."""
    session = get_session()

    try:
        rows = (
            session.query(Ingredient.normalized_name)
            .join(
                ProductIngredient,
                ProductIngredient.ingredient_id == Ingredient.id
            )
            .filter(ProductIngredient.product_id == product_id)
            .all()
        )

        return [row[0] for row in rows if row[0]]

    finally:
        session.close()


def search_products(search_text):
    """Search products by name or brand."""
    session = get_session()

    try:
        query = session.query(Product)

        if search_text and search_text.strip():
            term = f"%{search_text.strip()}%"
            query = query.filter(
                or_(
                    Product.product_name.ilike(term),
                    Product.brand.ilike(term),
                )
            )

        return query.order_by(Product.product_name).all()

    finally:
        session.close()


def get_products_by_category(category):
    """Retrieve products belonging to a category."""
    session = get_session()

    try:
        return (
            session.query(Product)
            .filter(Product.category.ilike(category))
            .order_by(Product.product_name)
            .all()
        )

    finally:
        session.close()



def get_products_with_ingredient_details():
    """
    Retrieve product and ingredient information as plain dictionaries.
    Avoid returning detached SQLAlchemy objects.
    """
    session = get_session()

    try:
        rows = (
            session.query(
                Product,
                Ingredient.normalized_name,
                ProductIngredient.original_name,
            )
            .outerjoin(
                ProductIngredient,
                ProductIngredient.product_id == Product.id
            )
            .outerjoin(
                Ingredient,
                Ingredient.id == ProductIngredient.ingredient_id
            )
            .order_by(Product.id)
            .all()
        )

        results = []
        product_map = {}

        for product, normalized_name, original_name in rows:
            if product.id not in product_map:
                product_data = {
                    "id": product.id,
                    "source_dataset": product.source_dataset,
                    "source_product_id": product.source_product_id,
                    "product_name": product.product_name,
                    "brand": product.brand,
                    "category": product.category,
                    "subcategory": product.subcategory,
                    "description": product.description,
                    "original_price": product.original_price,
                    "price_inr": product.price_inr,
                    "currency_status": product.currency_status,
                    "size": product.size,
                    "rating": product.rating,
                    "rating_count": product.rating_count,
                    "product_url": product.product_url,
                    "raw_ingredients": product.raw_ingredients,
                    "how_to_use": product.how_to_use,
                    "country_of_origin": product.country_of_origin,
                    "has_complete_ingredient_list":
                        product.has_complete_ingredient_list,
                }

                product_map[product.id] = {
                    "product": product_data,
                    "ingredients": [],
                }

            if normalized_name or original_name:
                product_map[product.id]["ingredients"].append({
                    "normalized_name": normalized_name,
                    "original_name": original_name,
                })

        results = list(product_map.values())
        return results

    except Exception:
        logger.exception("Failed to retrieve product ingredient details.")
        raise

    finally:
        session.close()
