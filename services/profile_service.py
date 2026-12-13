
"""Business logic for personalized skin profiles."""

import json
import logging
import math
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from database.db import get_session
from database.models import SkinProfile


logger = logging.getLogger(__name__)


# Keep these choices consistent with the future Streamlit UI.
ALLOWED_SKIN_TYPES = {
    "oily",
    "dry",
    "combination",
    "normal",
    "sensitive",
    "unsure",
}

ALLOWED_CONCERNS = {
    "acne",
    "dryness",
    "dullness",
    "redness",
    "fine_lines",
    "hyperpigmentation",
    "oiliness",
    "uneven_texture",
    "blackheads",
    "whiteheads",
}

ALLOWED_GOALS = {
    "hydration",
    "oil_balance",
    "blemish_care",
    "even_looking_tone",
    "smooth_texture",
    "gentle_routine",
    "sun_protection",
}

ALLOWED_PRODUCT_TYPES = {
    "cleanser",
    "moisturizer",
    "sunscreen",
    "serum",
    "toner",
    "exfoliant",
    "mask",
}

MAX_LIST_ITEMS = 10
MAX_ITEM_LENGTH = 50
MAX_NOTES_LENGTH = 500
MAX_BUDGET = 100000.0

PROFILE_FIELDS = {
    "skin_type",
    "skin_concerns",
    "ingredient_sensitivities",
    "skincare_goals",
    "preferred_product_types",
    "budget_min",
    "budget_max",
    "additional_preferences",
}


def _validate_user_id(user_id):
    """Validate a database user ID."""

    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("A valid user ID is required.")


def _serialize_list(values, field_name, allowed_values=None):
    """Validate, normalize, deduplicate and serialize selections."""

    if values is None:
        values = []

    if not isinstance(values, list):
        raise ValueError(f"{field_name} must be provided as a list.")

    if len(values) > MAX_LIST_ITEMS:
        raise ValueError(
            f"You can select a maximum of {MAX_LIST_ITEMS} items for {field_name}."
        )

    cleaned = []
    seen = set()

    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid selection in {field_name}.")

        value = " ".join(value.strip().lower().split())

        if len(value) > MAX_ITEM_LENGTH:
            raise ValueError(
                f"Each {field_name} item must be at most "
                f"{MAX_ITEM_LENGTH} characters."
            )

        if allowed_values is not None and value not in allowed_values:
            raise ValueError(f"Invalid selection in {field_name}: {value}")

        if value not in seen:
            cleaned.append(value)
            seen.add(value)

    return json.dumps(cleaned, ensure_ascii=False)


def _validate_budget(value, field_name):
    """Validate a numeric, finite, non-negative budget."""

    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a valid number.")

    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number.")

    if value < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    if value > MAX_BUDGET:
        raise ValueError(
            f"{field_name} cannot exceed {MAX_BUDGET:,.0f}."
        )

    return float(value)


def _validate_notes(value):
    """Validate optional additional preferences."""

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Additional preferences must be text.")

    value = value.strip()

    if len(value) > MAX_NOTES_LENGTH:
        raise ValueError(
            f"Additional preferences cannot exceed {MAX_NOTES_LENGTH} characters."
        )

    return value or None


def _validate_profile(data):
    """Validate all profile fields before saving."""

    if not isinstance(data, dict):
        raise ValueError("Profile data must be provided as a dictionary.")

    unknown_fields = set(data.keys()) - PROFILE_FIELDS

    if unknown_fields:
        raise ValueError("Profile contains unsupported fields.")

    skin_type = data.get("skin_type")

    if not isinstance(skin_type, str):
        raise ValueError("Please select a valid skin type.")

    skin_type = skin_type.strip().lower()

    if skin_type not in ALLOWED_SKIN_TYPES:
        raise ValueError("Please select a valid skin type.")

    budget_min = _validate_budget(data.get("budget_min"), "Minimum budget")
    budget_max = _validate_budget(data.get("budget_max"), "Maximum budget")

    if (
        budget_min is not None
        and budget_max is not None
        and budget_min > budget_max
    ):
        raise ValueError("Minimum budget cannot exceed maximum budget.")

    return {
        "skin_type": skin_type,
        "skin_concerns": _serialize_list(
            data.get("skin_concerns"),
            "skin concerns",
            ALLOWED_CONCERNS,
        ),
        "ingredient_sensitivities": _serialize_list(
            data.get("ingredient_sensitivities"),
            "ingredient sensitivities",
        ),
        "skincare_goals": _serialize_list(
            data.get("skincare_goals"),
            "skincare goals",
            ALLOWED_GOALS,
        ),
        "preferred_product_types": _serialize_list(
            data.get("preferred_product_types"),
            "preferred product types",
            ALLOWED_PRODUCT_TYPES,
        ),
        "budget_min": budget_min,
        "budget_max": budget_max,
        "additional_preferences": _validate_notes(
            data.get("additional_preferences")
        ),
    }


def _load_list(value):
    """Safely load a JSON list stored in the database."""

    try:
        result = json.loads(value or "[]")
        return result if isinstance(result, list) else []
    except (TypeError, ValueError):
        logger.warning("Invalid JSON list found in a skin profile.")
        return []


def profile_to_dict(profile):
    """Convert a profile ORM object into a safe dictionary."""

    if profile is None:
        return None

    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "skin_type": profile.skin_type,
        "skin_concerns": _load_list(profile.skin_concerns),
        "ingredient_sensitivities": _load_list(
            profile.ingredient_sensitivities
        ),
        "skincare_goals": _load_list(profile.skincare_goals),
        "preferred_product_types": _load_list(
            profile.preferred_product_types
        ),
        "budget_min": profile.budget_min,
        "budget_max": profile.budget_max,
        "additional_preferences": profile.additional_preferences,
    }


def create_profile(user_id, data):
    """Create one skin profile for a registered user."""

    _validate_user_id(user_id)
    validated = _validate_profile(data)

    session = get_session()

    try:
        existing = (
            session.query(SkinProfile)
            .filter_by(user_id=user_id)
            .first()
        )

        if existing:
            raise ValueError("A skin profile already exists for this user.")

        profile = SkinProfile(user_id=user_id, **validated)
        session.add(profile)
        session.commit()
        session.refresh(profile)

        return profile_to_dict(profile)

    except IntegrityError as exc:
        session.rollback()
        raise ValueError(
            "A skin profile already exists for this user."
        ) from exc

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def get_profile(user_id):
    """Retrieve a user's skin profile as a dictionary."""

    _validate_user_id(user_id)
    session = get_session()

    try:
        profile = (
            session.query(SkinProfile)
            .filter_by(user_id=user_id)
            .first()
        )

        return profile_to_dict(profile)

    finally:
        session.close()


def update_profile(user_id, data):
    """Update supplied profile fields while preserving omitted fields."""

    _validate_user_id(user_id)

    if not isinstance(data, dict):
        raise ValueError("Profile data must be provided as a dictionary.")

    unknown_fields = set(data.keys()) - PROFILE_FIELDS

    if unknown_fields:
        raise ValueError("Profile contains unsupported fields.")

    session = get_session()

    try:
        profile = (
            session.query(SkinProfile)
            .filter_by(user_id=user_id)
            .first()
        )

        if not profile:
            raise ValueError("No skin profile found for this user.")

        # Merge new values with existing profile fields.
        merged_data = profile_to_dict(profile)

        # Remove database-only fields before validation.
        merged_data.pop("id", None)
        merged_data.pop("user_id", None)

        # Apply only the fields supplied for this update.
        merged_data.update(data)

        validated = _validate_profile(merged_data)

        for field, value in validated.items():
            setattr(profile, field, value)

        profile.updated_at = datetime.now(timezone.utc)

        session.commit()
        session.refresh(profile)

        return profile_to_dict(profile)

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def delete_profile(user_id):
    """Delete a user's skin profile."""

    _validate_user_id(user_id)
    session = get_session()

    try:
        profile = (
            session.query(SkinProfile)
            .filter_by(user_id=user_id)
            .first()
        )

        if not profile:
            return False

        session.delete(profile)
        session.commit()

        return True

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def get_profile_summary(user_id):
    """Return profile information needed by recommendations and the assistant."""

    profile = get_profile(user_id)

    if profile is None:
        return None

    return {
        "skin_type": profile["skin_type"],
        "skin_concerns": profile["skin_concerns"],
        "ingredient_sensitivities": profile["ingredient_sensitivities"],
        "skincare_goals": profile["skincare_goals"],
        "preferred_product_types": profile["preferred_product_types"],
        "budget_min": profile["budget_min"],
        "budget_max": profile["budget_max"],
    }
