
"""
Personalized Product Recommendations Page – SkincareAI

Features:
- Strict Budget Mode
- Expanded Catalogue Mode
- Hybrid recommendation engine integration
- Verified and unverified price labels
- Product match explanations
- Ingredient information
"""

import streamlit as st

from auth.guards import require_login, get_current_user_id
from services.recommendation_service import get_recommendations
from services.profile_service import get_profile


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Recommendations – SkincareAI",
    page_icon="🧴",
    layout="wide",
)


# =========================================================
# 2. AUTHENTICATION
# =========================================================

require_login()

user_id = get_current_user_id()


# =========================================================
# 3. PAGE HEADER
# =========================================================

st.title("Your Skincare Recommendations")

st.write(
    "Discover skincare products selected using your skin profile, "
    "preferences, concerns and ingredient information."
)


# =========================================================
# 4. CHECK SKIN PROFILE
# =========================================================

profile = get_profile(user_id)

if not profile:

    st.warning(
        "You haven't created your skin profile yet."
    )

    st.write(
        "Complete your skin profile to receive personalized "
        "product recommendations."
    )

    st.page_link(
        "pages/2_Skin_Profile.py",
        label="Create Skin Profile",
    )

    st.stop()


# =========================================================
# 5. RECOMMENDATION SETTINGS
# =========================================================

st.subheader("Recommendation Settings")

st.write(
    "Customize how many products you want to explore "
    "and choose your preferred catalogue mode."
)


limit = st.slider(
    "Number of products to display",
    min_value=5,
    max_value=25,
    value=10,
    step=5,
)


# =========================================================
# 6. CATALOGUE MODE SELECTION
# =========================================================

st.markdown("### Choose Catalogue Mode")

catalogue_choice = st.radio(
    "Select recommendation mode",
    options=[
        "Strict Budget Mode",
        "Expanded Catalogue Mode",
    ],
    index=0,
    horizontal=True,
    help=(
        "Strict mode uses verified INR prices only. "
        "Expanded mode also includes products with unknown currency."
    ),
)

if catalogue_choice == "Strict Budget Mode":

    catalogue_mode = "strict"

    st.info(
        "**Strict Budget Mode**\n\n"
        "Only products with verified INR prices that fit your "
        "saved budget will be displayed."
    )

else:

    catalogue_mode = "expanded"

    st.warning(
        "**Expanded Catalogue Mode**\n\n"
        "Products with unknown currency may also appear. "
        "Their prices are unverified, so they cannot be "
        "considered confirmed budget matches."
    )


# =========================================================
# 7. GENERATE RECOMMENDATIONS
# =========================================================

generate_clicked = st.button(
    "Generate Recommendations",
    type="primary",
    use_container_width=True,
)


if generate_clicked:

    st.session_state["generate_recommendations"] = True

    st.session_state["recommendation_mode"] = catalogue_mode

    st.session_state["recommendation_limit"] = limit


# Regenerate when settings change after a previous generation.
previous_mode = st.session_state.get("recommendation_mode")
previous_limit = st.session_state.get("recommendation_limit")

if (
    "generate_recommendations" in st.session_state
    and (
        previous_mode != catalogue_mode
        or previous_limit != limit
    )
):

    st.session_state["recommendation_mode"] = catalogue_mode
    st.session_state["recommendation_limit"] = limit
    st.session_state["generate_recommendations"] = True


if not st.session_state.get("generate_recommendations", False):

    st.info(
        "Choose your recommendation settings and click "
        "**Generate Recommendations** to continue."
    )

    st.stop()


# =========================================================
# 8. CALL RECOMMENDATION ENGINE
# =========================================================

with st.spinner("Analyzing your skin profile and finding products..."):

    try:

        recommendations = get_recommendations(
            user_id=user_id,
            limit=limit,
            catalogue_mode=catalogue_mode,
        )

    except Exception:

        st.error(
            "Unable to generate recommendations. "
            "Please check the application logs."
        )

        st.exception(Exception("Recommendation generation failed."))

        st.stop()


# =========================================================
# 9. HANDLE EMPTY RESULTS
# =========================================================

if not recommendations:

    st.warning(
        "No matching products were found for your current settings."
    )

    if catalogue_mode == "strict":

        st.write(
            "Your saved budget and product preferences may be "
            "limiting the available products."
        )

        st.info(
            "You can try Expanded Catalogue Mode to explore "
            "additional products with unverified currency."
        )

    else:

        st.write(
            "Try reviewing your skin profile, selected concerns, "
            "ingredient sensitivities or preferred product types."
        )

    st.stop()


# =========================================================
# 10. RECOMMENDATION SUMMARY
# =========================================================

st.divider()

st.subheader("Recommended Products")

st.success(
    f"Found {len(recommendations)} matching products."
)


verified_count = sum(
    1
    for product in recommendations
    if product.get("currency_status") == "verified_inr"
)

unverified_count = sum(
    1
    for product in recommendations
    if product.get("currency_status") != "verified_inr"
)


col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "Total Products",
        len(recommendations),
    )

with col2:

    st.metric(
        "Verified INR Prices",
        verified_count,
    )

with col3:

    st.metric(
        "Unverified Currency",
        unverified_count,
    )


st.caption(
    "Match percentages represent catalogue relevance to your "
    "stated preferences. They are not probabilities of success "
    "or measures of clinical effectiveness."
)


# =========================================================
# 11. PRODUCT CARDS
# =========================================================

for index, product in enumerate(recommendations, start=1):

    with st.container(border=True):

        # -------------------------------------------------
        # PRODUCT NAME AND MATCH SCORE
        # -------------------------------------------------

        col1, col2 = st.columns([4, 1])

        with col1:

            product_name = product.get(
                "product_name",
                "Unnamed Product",
            )

            st.subheader(
                f"{index}. {product_name}"
            )

            brand = product.get("brand")

            if brand:

                st.caption(
                    f"Brand: {brand}"
                )

            product_type = product.get(
                "display_product_type",
                "Not specified",
            )

            st.write(
                f"**Product Type:** {product_type.title()}"
            )

        with col2:

            st.metric(
                "Match Score",
                f"{product.get('match_percentage', 0):.1f}%",
            )


        # -------------------------------------------------
        # PRICE INFORMATION
        # -------------------------------------------------

        st.markdown("#### Price Information")

        price = product.get("price_inr")
        currency_status = product.get("currency_status")

        if (
            currency_status == "verified_inr"
            and price is not None
        ):

            st.write(
                f"**Verified Price:** ₹{float(price):,.2f}"
            )

            if product.get("budget_status") == "within_budget":

                st.caption(
                    "This verified INR price falls within your saved budget."
                )

            else:

                st.caption(
                    "Price is verified in INR. No budget match is claimed."
                )

        else:

            st.warning(
                "Currency not verified. This product's price "
                "cannot be confirmed as INR or matched against "
                "your saved budget."
            )

            original_price = product.get("original_price")

            if original_price is not None:

                st.caption(
                    f"Dataset-listed price: {original_price}"
                )


        # -------------------------------------------------
        # MATCHED CONCERNS
        # -------------------------------------------------

        matched_concerns = product.get(
            "matched_concerns",
            [],
        )

        if matched_concerns:

            st.write(
                "**Matching Concerns:** "
                + ", ".join(matched_concerns)
            )


        # -------------------------------------------------
        # MATCHED GOALS
        # -------------------------------------------------

        matched_goals = product.get(
            "matched_goals",
            [],
        )

        if matched_goals:

            st.write(
                "**Matching Goals:** "
                + ", ".join(matched_goals)
            )


        # -------------------------------------------------
        # EXPLANATION
        # -------------------------------------------------

        reasons = product.get("reasons", [])

        if reasons:

            st.markdown("#### Why This Product Was Recommended")

            for reason in reasons:

                st.write(f"- {reason}")


        # -------------------------------------------------
        # INGREDIENT INFORMATION
        # -------------------------------------------------

        ingredients = product.get("ingredients", [])

        with st.expander("View Ingredient Information"):

            if ingredients:

                for ingredient in ingredients:

                    if isinstance(ingredient, dict):

                        ingredient_name = (
                            ingredient.get("normalized_name")
                            or ingredient.get("original_name")
                        )

                    else:

                        ingredient_name = str(ingredient)

                    if ingredient_name:

                        st.write(
                            f"- {ingredient_name}"
                        )

            else:

                st.write(
                    "No ingredient information is available "
                    "for this product in the dataset."
                )


        if product.get("has_complete_ingredient_list"):

            st.caption(
                "Complete ingredient list is available in the dataset."
            )

        else:

            st.caption(
                "Ingredient list is incomplete or unavailable. "
                "Check the manufacturer's product label."
            )


        # -------------------------------------------------
        # PRODUCT SOURCE
        # -------------------------------------------------

        product_url = product.get("product_url")

        if (
            product_url
            and isinstance(product_url, str)
            and product_url.startswith(("https://", "http://"))
        ):

            st.link_button(
                "View Product Source",
                product_url,
            )


# =========================================================
# 12. DISCLAIMER
# =========================================================

st.divider()

st.markdown("### Important Information")

st.caption(
    "SkincareAI provides informational product matching based "
    "on catalogue data and user preferences. Match scores do not "
    "indicate clinical effectiveness or guarantee results. "
    "Ingredient information may be incomplete. Always verify "
    "the manufacturer's product label. For persistent or "
    "concerning skin problems, consult a qualified professional."
)
