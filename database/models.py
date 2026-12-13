"""
SQLAlchemy models.

Phase 1: User (authentication) — DO NOT change behaviour.
Phase 2: Product, Ingredient, ProductIngredient catalogue tables.
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


# ---------------------------------------------------------------------------
# Phase 1 — Authentication (unchanged)
# ---------------------------------------------------------------------------

class User(Base):
    """Registered application user."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_login = Column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"


# ---------------------------------------------------------------------------
# Phase 2 — Product catalogue
# ---------------------------------------------------------------------------

class Product(Base):
    """Skincare product from one of the source datasets."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint(
            "source_dataset",
            "source_product_id",
            name="uq_product_source",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_dataset = Column(String(50), nullable=False, index=True)
    source_product_id = Column(String(100), nullable=False)
    product_name = Column(String(500), nullable=False)
    brand = Column(String(200), nullable=True)
    category = Column(String(100), nullable=True, index=True)
    subcategory = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    original_price = Column(Float, nullable=True)
    price_inr = Column(Float, nullable=True)
    currency_status = Column(String(30), nullable=False, default="unknown")
    size = Column(String(100), nullable=True)
    rating = Column(Float, nullable=True)
    rating_count = Column(Integer, nullable=True)
    product_url = Column(Text, nullable=True)
    raw_ingredients = Column(Text, nullable=True)
    how_to_use = Column(Text, nullable=True)
    country_of_origin = Column(String(100), nullable=True)
    has_complete_ingredient_list = Column(Boolean, nullable=False, default=False)
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    product_ingredients = relationship(
        "ProductIngredient",
        back_populates="product",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Product id={self.id} "
            f"source={self.source_dataset!r} "
            f"name={self.product_name!r}>"
        )


class Ingredient(Base):
    """
    Ingredient reference (primarily from CureSkin flags + observed names).
    inci_name is the preferred unique identifier when available.
    """

    __tablename__ = "ingredients"
    __table_args__ = (
        UniqueConstraint("normalized_name", name="uq_ingredient_normalized"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    inci_name = Column(String(300), nullable=True, unique=True, index=True)
    display_name = Column(String(300), nullable=True)
    normalized_name = Column(String(300), nullable=False, index=True)
    function = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=True)
    fa_trigger = Column(Boolean, nullable=True)
    comedogenic = Column(Boolean, nullable=True)
    fragrance = Column(Boolean, nullable=True)
    eu_allergen = Column(Boolean, nullable=True)
    alcohol_type = Column(String(50), nullable=True)
    pregnancy_caution = Column(Boolean, nullable=True)
    product_count = Column(Integer, nullable=True)
    source_dataset = Column(String(50), nullable=True)

    product_ingredients = relationship(
        "ProductIngredient",
        back_populates="ingredient",
    )

    def __repr__(self) -> str:
        return f"<Ingredient id={self.id} normalized={self.normalized_name!r}>"


class ProductIngredient(Base):
    """Link between a product and an ingredient, with original spelling and order."""

    __tablename__ = "product_ingredients"
    __table_args__ = (
        UniqueConstraint(
            "product_id",
            "ingredient_id",
            "original_name",
            name="uq_product_ingredient_link",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ingredient_id = Column(
        Integer,
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_name = Column(String(300), nullable=False)
    ingredient_position = Column(Integer, nullable=True)
    match_status = Column(String(30), nullable=False, default="unmatched")
    # match_status values: exact, synonym, unmatched

    product = relationship("Product", back_populates="product_ingredients")
    ingredient = relationship("Ingredient", back_populates="product_ingredients")

    def __repr__(self) -> str:
        return (
            f"<ProductIngredient product={self.product_id} "
            f"ingredient={self.ingredient_id} status={self.match_status}>"
        )

# ---------------------------------------------------------------------------
# Phase 3 — Personalized skin profiling
# ---------------------------------------------------------------------------

class SkinProfile(Base):
    """Personalized skincare preferences belonging to one user."""

    __tablename__ = "skin_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    skin_type = Column(String(50), nullable=False)

    # Stored as JSON strings for multiple selections.
    skin_concerns = Column(Text, nullable=False, default="[]")
    ingredient_sensitivities = Column(Text, nullable=False, default="[]")
    skincare_goals = Column(Text, nullable=False, default="[]")
    preferred_product_types = Column(Text, nullable=False, default="[]")

    budget_min = Column(Float, nullable=True)
    budget_max = Column(Float, nullable=True)

    additional_preferences = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = relationship("User", backref="skin_profile")

    def __repr__(self) -> str:
        return (
            f"<SkinProfile id={self.id} "
            f"user_id={self.user_id} "
            f"skin_type={self.skin_type!r}>"
        )

# ---------------------------------------------------------------------------
# Authentication sessions
# ---------------------------------------------------------------------------

class AuthSession(Base):
    """Server-side record of an authenticated browser session."""

    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    token_hash = Column(String(64), nullable=False, unique=True, index=True)

    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    expires_at = Column(DateTime, nullable=False)

    user = relationship("User", backref="auth_sessions")