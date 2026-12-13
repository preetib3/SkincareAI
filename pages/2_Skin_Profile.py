
"""
SkincareAI - Personalized Skin Profile page.
Allows authenticated users to create and update their skin profiles.
"""

import streamlit as st

from auth.guards import require_login, get_current_user_id
from services.profile_service import (
    ALLOWED_SKIN_TYPES,
    ALLOWED_CONCERNS,
    ALLOWED_GOALS,
    ALLOWED_PRODUCT_TYPES,
    create_profile,
    get_profile,
    update_profile,
)

st.set_page_config(
    page_title="Skin Profile - SkincareAI",
    page_icon="🧴",
    layout="wide",
)

# Protect this page
require_login()

user_id = get_current_user_id()

st.title("🧴 Your Skin Profile")
st.caption("Tell us about your skincare preferences to personalize recommendations.")

# Display labels while preserving the service's canonical values.
SKIN_TYPE_LABELS = {
    "oily": "Oily",
    "dry": "Dry",
    "combination": "Combination",
    "normal": "Normal",
    "sensitive": "Sensitive",
    "unsure": "Not sure",
}

CONCERN_LABELS = {
    "acne": "Acne / blemishes",
    "dryness": "Dryness",
    "dullness": "Dullness",
    "redness": "Redness",
    "fine_lines": "Fine lines",
    "hyperpigmentation": "Dark spots / pigmentation",
    "oiliness": "Excess oiliness",
    "uneven_texture": "Uneven texture",
    "blackheads": "Blackheads",
    "whiteheads": "Whiteheads",
}

GOAL_LABELS = {
    "hydration": "Hydration",
    "oil_balance": "Oil balance",
    "blemish_care": "Blemish care",
    "even_looking_tone": "More even-looking skin tone",
    "smooth_texture": "Smoother skin texture",
    "gentle_routine": "Gentle skincare routine",
    "sun_protection": "Sun protection",
}

PRODUCT_LABELS = {
    "cleanser": "Cleanser",
    "moisturizer": "Moisturizer",
    "sunscreen": "Sunscreen",
    "serum": "Serum",
    "toner": "Toner",
    "exfoliant": "Exfoliant",
    "mask": "Face mask",
}

# Load existing profile
try:
    existing_profile = get_profile(user_id)
except Exception as exc:
    st.error(f"Could not load your profile: {exc}")
    st.stop()

is_editing = existing_profile is not None

if is_editing:
    st.success("You already have a saved skin profile. You can update it below.")
else:
    st.info("Complete the form below to create your skin profile.")

# Existing values or safe defaults
current_skin_type = (
    existing_profile["skin_type"] if is_editing else "unsure"
)
current_concerns = (
    existing_profile["skin_concerns"] if is_editing else []
)
current_sensitivities = (
    existing_profile["ingredient_sensitivities"] if is_editing else []
)
current_goals = (
    existing_profile["skincare_goals"] if is_editing else []
)
current_products = (
    existing_profile["preferred_product_types"] if is_editing else []
)
current_budget_min = (
    existing_profile["budget_min"] if is_editing else None
)
current_budget_max = (
    existing_profile["budget_max"] if is_editing else None
)
current_preferences = (
    existing_profile["additional_preferences"] or ""
    if is_editing else ""
)

with st.form("skin_profile_form"):

    st.subheader("1. Skin Type")

    skin_type = st.selectbox(
        "How would you describe your skin type?",
        options=list(ALLOWED_SKIN_TYPES),
        format_func=lambda value: SKIN_TYPE_LABELS.get(value, value.title()),
        index=list(ALLOWED_SKIN_TYPES).index(current_skin_type),
    )

    st.divider()
    st.subheader("2. Skin Concerns")

    concerns = st.multiselect(
        "Select the concerns you want your routine to address.",
        options=sorted(ALLOWED_CONCERNS),
        default=[
            item for item in current_concerns
            if item in ALLOWED_CONCERNS
        ],
        format_func=lambda value: CONCERN_LABELS.get(value, value.title()),
    )

    st.divider()
    st.subheader("3. Ingredient Sensitivities")

    sensitivities_text = st.text_input(
        "Ingredients you know you are sensitive or allergic to",
        value=", ".join(current_sensitivities),
        help="Enter only ingredients you already know you need to avoid, separated by commas.",
        placeholder="Example: fragrance, ingredient name",
    )

    st.divider()
    st.subheader("4. Skincare Goals")

    goals = st.multiselect(
        "What are your skincare goals?",
        options=sorted(ALLOWED_GOALS),
        default=[
            item for item in current_goals
            if item in ALLOWED_GOALS
        ],
        format_func=lambda value: GOAL_LABELS.get(value, value.title()),
    )

    st.divider()
    st.subheader("5. Preferred Product Types")

    product_types = st.multiselect(
        "Which product categories do you prefer?",
        options=sorted(ALLOWED_PRODUCT_TYPES),
        default=[
            item for item in current_products
            if item in ALLOWED_PRODUCT_TYPES
        ],
        format_func=lambda value: PRODUCT_LABELS.get(value, value.title()),
    )

    st.divider()
    st.subheader("6. Budget")

    budget_col1, budget_col2 = st.columns(2)

    with budget_col1:
        budget_min = st.number_input(
            "Minimum budget (₹)",
            min_value=0.0,
            max_value=100000.0,
            value=float(current_budget_min or 0),
            step=100.0,
        )

    with budget_col2:
        budget_max = st.number_input(
            "Maximum budget (₹)",
            min_value=0.0,
            max_value=100000.0,
            value=float(current_budget_max or 0),
            step=100.0,
            help="Enter 0 if you do not want to set a maximum.",
        )

    st.divider()
    st.subheader("7. Additional Preferences")

    additional_preferences = st.text_area(
        "Anything else we should consider?",
        value=current_preferences,
        max_chars=500,
        placeholder="Optional preferences about product texture, fragrance, or routine.",
    )

    submitted = st.form_submit_button(
        "Update Profile" if is_editing else "Save Skin Profile",
        type="primary",
        use_container_width=True,
    )

if submitted:

    # Convert comma-separated text into a list.
    sensitivities = [
        item.strip()
        for item in sensitivities_text.split(",")
        if item.strip()
    ]

    # Convert zero maximum to None (no maximum budget).
    minimum = budget_min if budget_min > 0 else None
    maximum = budget_max if budget_max > 0 else None

    if minimum is not None and maximum is not None and minimum > maximum:
        st.error("Minimum budget cannot be greater than maximum budget.")

    else:
        profile_data = {
            "skin_type": skin_type,
            "skin_concerns": concerns,
            "ingredient_sensitivities": sensitivities,
            "skincare_goals": goals,
            "preferred_product_types": product_types,
            "budget_min": minimum,
            "budget_max": maximum,
            "additional_preferences": additional_preferences.strip() or None,
        }

        try:
            if is_editing:
                result = update_profile(user_id, profile_data)
            else:
                result = create_profile(user_id, profile_data)

            if result:
                st.success("Your skin profile has been saved successfully!")
                st.rerun()
            else:
                st.error("Could not save your profile. Please try again.")

        except (ValueError, TypeError) as exc:
            st.error(f"Please check your entries: {exc}")

        except Exception:
            st.error("An unexpected error occurred while saving your profile.")
            st.exception(Exception("Profile save failed"))

# Show saved profile summary
if is_editing:
    st.divider()
    st.subheader("Your Saved Profile")

    st.write(f"**Skin type:** {SKIN_TYPE_LABELS.get(current_skin_type, current_skin_type)}")

    st.write(
        "**Concerns:** "
        + (", ".join(CONCERN_LABELS.get(x, x) for x in current_concerns)
           if current_concerns else "None selected")
    )

    st.write(
        "**Skincare goals:** "
        + (", ".join(GOAL_LABELS.get(x, x) for x in current_goals)
           if current_goals else "None selected")
    )

    st.write(
        "**Preferred products:** "
        + (", ".join(PRODUCT_LABELS.get(x, x) for x in current_products)
           if current_products else "None selected")
    )

    st.write(
        "**Ingredient sensitivities:** "
        + (", ".join(current_sensitivities)
           if current_sensitivities else "None specified")
    )

    st.write(
        f"**Budget:** ₹{current_budget_min or 0:,.0f} – "
        f"{'No maximum' if current_budget_max is None else f'₹{current_budget_max:,.0f}'}"
    )
