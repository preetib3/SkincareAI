
"""
Hybrid Skincare Recommendation Engine – SkincareAI

Features:
- Conservative facial skincare filtering
- Strict verified-INR budget mode
- Expanded catalogue mode
- Ingredient sensitivity filtering
- Product preference filtering
- Marketing-text-based concern and goal matching
- TF-IDF similarity
- Explainable recommendation scores
- Duplicate product removal

Match percentage measures catalogue relevance,
not clinical effectiveness.
"""

import json
import logging
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.profile_service import get_profile
from services.product_service import get_products_with_ingredient_details


logger = logging.getLogger(__name__)


# =========================================================
# 1. PRODUCT CLASSIFICATION
# =========================================================


# =========================================================
# 1. PRODUCT CLASSIFICATION
# =========================================================

ALLOWED_SUBCATEGORIES = {
    "serum",
    "cleanser",
    "moisturizer",
    "moisturiser",
    "sunscreen",
    "exfoliant",
    "toner",
    "eye treatment",
    "essence",
    "face oil",
    "mask",
}

# Exclude products that are not intended for facial skincare.
# These rules apply regardless of the database subcategory.
EXCLUDED_PRODUCT_TERMS = {
    # Hair and scalp
    "hair",
    "haircare",
    "hair care",
    "hairfall",
    "hair fall",
    "hair growth",
    "hair removal",
    "hair mask",
    "dandruff",
    "scalp",
    "frizz",
    "shampoo",
    "conditioner",
    "hair oil",

    # Lip products
    "lip",
    "lipbalm",
    "lip balm",
    "lip gloss",
    "lipgloss",
    "lipstick",
    "lip serum",
    "lip care",
    "lip treatment",
    "lip mask",
    "lip liner",
    "lipliner",

    # Body products
    "body wash",
    "bodywash",
    "body lotion",
    "body scrub",
    "body butter",
    "body oil",
    "body serum",
    "body mist",
    "body care",
    "body mask",
    "body polish",
    "bathing bar",
    "bath soap",

    # Hands and feet
    "hand cream",
    "hand mask",
    "hand scrub",
    "foot cream",
    "foot mask",
    "foot scrub",
    "feet",
    "pedicure",

    # Other non-facial categories
    "underarm",
    "deodorant",
    "perfume",
    "nail polish",
    "makeup",
    "foundation",
    "concealer",
    "blush",
    "mascara",
    "eyeliner",
    "eyeshadow",

    # Hair removal products
    "hair removal cream",
    "depilatory",
}

NON_FACIAL_MASK_TERMS = {
    "hair mask",
    "foot mask",
    "hand mask",
    "lip mask",
    "eye mask",
    "under eye mask",
    "under eye patch",
    "eye patch",
    "eye patches",
    "under eye patches",
    "underarm mask",
    "body mask",
    "nose strip",
    "nose strips",
    "pore strip",
    "pore strips",
}

KIT_TERMS = {
    "gift set",
    "combo pack",
    "combination pack",
    "makeup kit",
    "beauty kit",
    "multi mask kit",
}

# Exclude products containing prescription-medicine ingredients
# from automated product recommendations.
MEDICINAL_PRODUCT_TERMS = {
    "adapalene",
    "tretinoin",
    "isotretinoin",
    "clindamycin",
    "mometasone",
    "betamethasone",
    "hydroquinone",
    "prescription",
}



# =========================================================
# 2. CONCERN AND GOAL KEYWORDS
# =========================================================

CONCERN_KEYWORDS = {
    "acne": [
        "acne", "acne prone", "blemish", "blemishes",
        "pimple", "pimples", "breakout", "breakouts",
        "acne marks", "acne care", "acne treatment",
        "spots", "zit", "zits",
    ],
    "blackheads": [
        "blackhead", "blackheads", "black head",
        "black heads", "pore cleansing", "clogged pores",
        "unclog pores",
    ],
    "whiteheads": [
        "whitehead", "whiteheads", "white head",
        "white heads", "clogged pores",
    ],
    "hyperpigmentation": [
        "hyperpigmentation", "pigmentation",
        "dark spots", "dark spot", "dark marks",
        "uneven skin tone", "skin discoloration",
        "discolouration", "post acne marks",
        "pigmentation care",
    ],
    "dryness": [
        "dry skin", "dryness", "very dry skin",
        "dehydrated skin", "flaky skin",
    ],
    "dullness": [
        "dull skin", "dullness", "glowing skin",
        "radiant skin", "skin radiance",
        "bright complexion",
    ],
    "redness": [
        "redness", "red skin", "soothing",
        "calming", "skin irritation",
    ],
    "fine_lines": [
        "fine lines", "wrinkles", "anti ageing",
        "anti aging", "ageing signs", "aging signs",
    ],
    "oiliness": [
        "oily skin", "excess oil", "oil control",
        "sebum control", "shine control",
        "excess sebum",
    ],
    "uneven_texture": [
        "uneven texture", "rough texture",
        "skin texture", "smooth texture",
        "textured skin", "rough skin",
    ],
}

GOAL_KEYWORDS = {
    "hydration": [
        "hydration", "hydrating", "moisturizing",
        "moisturising", "moisture", "deeply moisturizes",
        "deeply moisturises", "hydrated skin",
    ],
    "smooth_texture": [
        "smooth texture", "smoother skin",
        "skin texture", "rough texture",
        "exfoliation", "exfoliating",
        "skin resurfacing", "smooth skin",
    ],
    "even_looking_tone": [
        "even skin tone", "even looking tone", "even looking skin",
        "brightening", "brighter skin", "glowing skin",
        "radiant skin", "skin radiance",
    ],
    "oil_balance": [
        "oil balance", "balances oil", "balanced oil",
        "oil control", "controls oil", "excess oil",
        "matte finish", "sebum control", "shine control",
    ],
    "blemish_care": [
        "blemish care", "blemish", "blemishes",
        "acne prone", "acne care", "acne treatment",
        "breakout", "breakouts", "pimple", "pimples",
    ],
    "gentle_routine": [
        "gentle", "gentle cleanser", "gentle formula",
        "mild formula", "fragrance free",
    ],
    "sun_protection": [
        "sun protection", "uv protection",
        "broad spectrum", "spf",
        "sun screen", "sunblock",
    ],
    # Not currently offered in the profile form. Kept so existing
    # references to it keep working.
    "barrier_support": [
        "skin barrier", "barrier repair",
        "barrier support", "barrier strengthening",
        "barrier protection",
    ],
}


# =========================================================
# 3. DATA ACCESS HELPERS
# =========================================================

def _get_product_record(record):
    """Extract nested product details when present."""

    if isinstance(record, dict):
        nested_product = record.get("product")

        if isinstance(nested_product, dict):
            return nested_product

    return record


def _get_value(data, key, default=None):
    """Read fields from nested or flat product records."""

    if isinstance(data, dict):

        if key == "ingredients" and key in data:
            return data.get(key, default)

        product = _get_product_record(data)

        if isinstance(product, dict):
            return product.get(key, data.get(key, default))

    return getattr(data, key, default)


def _parse_list(value):
    """Convert JSON/list fields into Python lists."""

    if value is None:
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, tuple):
        return list(value)

    if isinstance(value, str):
        try:
            parsed = json.loads(value)

            if isinstance(parsed, list):
                return parsed

        except (ValueError, TypeError):
            pass

    return []


# =========================================================
# 4. TEXT HELPERS
# =========================================================

def normalize_text(value):
    """Normalize text for searching and comparison."""

    if value is None:
        return ""

    text = str(value).lower()
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def find_keywords(table, name):
    """
    Return the keyword phrases for a goal or concern.

    Both the dictionary keys and the requested name are normalized the
    same way, so "fine_lines" finds the "fine_lines" entry. If no entry
    exists, the normalized name itself is used as the only keyword.
    """

    normalized_name = normalize_text(name)

    for key, phrases in table.items():
        if normalize_text(key) == normalized_name:
            return phrases

    return [normalized_name]


def contains_phrase(text, phrase):
    """Check whether a complete phrase exists in text."""

    normalized_text = normalize_text(text)
    normalized_phrase = normalize_text(phrase)

    if not normalized_text or not normalized_phrase:
        return False

    return (
        f" {normalized_phrase} "
        in f" {normalized_text} "
    )


def get_product_marketing_text(product):
    """
    Return product marketing information.

    Ingredient names are deliberately excluded.
    """

    fields = [
        _get_value(product, "product_name", ""),
        _get_value(product, "brand", ""),
        _get_value(product, "category", ""),
        _get_value(product, "subcategory", ""),
        _get_value(product, "description", ""),
    ]

    return normalize_text(
        " ".join(str(value or "") for value in fields)
    )


def get_product_text(product):
    """Return broader product text, including ingredients."""

    parts = [
        get_product_marketing_text(product),
        _get_value(product, "raw_ingredients", ""),
        _get_value(product, "how_to_use", ""),
    ]

    ingredients = _get_value(product, "ingredients", [])

    if isinstance(ingredients, list):

        for ingredient in ingredients:

            if isinstance(ingredient, dict):
                parts.append(
                    ingredient.get("normalized_name", "")
                )
                parts.append(
                    ingredient.get("original_name", "")
                )
            else:
                parts.append(str(ingredient))

    return normalize_text(
        " ".join(str(value or "") for value in parts)
    )



# =========================================================
# 5. PRODUCT TYPE CLASSIFICATION
# =========================================================

def get_display_product_type(product):
    """
    Identify the display category of a facial skincare product.

    This function identifies product type only.
    Eligibility is separately checked by
    is_facial_skincare_product().
    """

    name = normalize_text(
        _get_value(product, "product_name", "")
    )

    subcategory = normalize_text(
        _get_value(product, "subcategory", "")
    )

    # Eye creams and eye serums remain supported.
    
    if any(term in name for term in [
    "eye cream",
    "eye gel",
    "eye serum",
    "eye treatment",
    "eye balm",
    "under eye cream",
    "under eye serum",
    "under eye balm",
]):
     return "eye treatment"


    if (
        "sunscreen" in name
        or re.search(r"\bspf\s*\d+", name)
    ):
        return "sunscreen"

    if any(term in name for term in [
        "face wash",
        "facial cleanser",
        "face cleanser",
        "cleansing gel",
        "cleansing foam",
    ]):
        return "cleanser"

    if any(term in name for term in [
        "moisturizer",
        "moisturiser",
        "moisturizing cream",
        "moisturising cream",
        "night cream",
        "day cream",
        "face cream",
    ]):
        return "moisturizer"

    if any(term in name for term in [
        "exfoliant",
        "exfoliating",
        "face scrub",
        "facial scrub",
        "peel solution",
        "peeling solution",
        "peel pads",
        "facial peel",
    ]):
        return "exfoliant"

    if "toner" in name:
        return "toner"

    if "essence" in name:
        return "essence"

    if any(term in name for term in [
        "face oil",
        "facial oil",
    ]):
        return "face oil"

    if any(term in name for term in [
        "face mask",
        "facial mask",
        "clay mask",
        "sleeping mask",
        "sheet mask",
    ]):
        return "mask"

    if "serum" in name:
        return "serum"

    if subcategory in ALLOWED_SUBCATEGORIES:
        return subcategory

    return None


def is_facial_skincare_product(product):
    """
    Conservatively determine whether a product belongs
    in the facial skincare recommendation catalogue.

    A product must:
    1. Have an allowed database subcategory.
    2. Not contain excluded non-facial product terms.
    3. Not be a non-facial mask or patch.
    4. Not be a kit.
    5. Not contain excluded medicinal product terms.
    6. Have a recognized display product type.
    """

    subcategory = normalize_text(
        _get_value(product, "subcategory", "")
    )

    name = normalize_text(
        _get_value(product, "product_name", "")
    )

    description = normalize_text(
        _get_value(product, "description", "")
    )

    combined = f"{name} {description}"

    # Database category must be supported.
    if subcategory not in ALLOWED_SUBCATEGORIES:
        return False

    # Exclude non-facial products regardless of category.
    for term in EXCLUDED_PRODUCT_TERMS:
        if contains_phrase(combined, term):
            return False

    # Exclude non-facial masks, patches and strips.
    for term in NON_FACIAL_MASK_TERMS:
        if contains_phrase(combined, term):
            return False

    # Exclude kits and bundles.
    for term in KIT_TERMS:
        if contains_phrase(combined, term):
            return False

    # Exclude prescription-medicine products.
    for term in MEDICINAL_PRODUCT_TERMS:
        if contains_phrase(combined, term):
            return False

    return get_display_product_type(product) is not None



# =========================================================
# 6. DUPLICATE HANDLING
# =========================================================

def get_product_dedup_keys(product):
    """Identify duplicate products without relying on price."""

    keys = set()

    url = _get_value(product, "product_url")

    if url:
        keys.add(("url", str(url).strip().lower()))

    source_dataset = _get_value(product, "source_dataset")
    source_product_id = _get_value(product, "source_product_id")

    if source_dataset and source_product_id:
        keys.add((
            "source",
            str(source_dataset).strip().lower(),
            str(source_product_id).strip().lower(),
        ))

    name = normalize_text(
        _get_value(product, "product_name", "")
    )

    brand = normalize_text(
        _get_value(product, "brand", "")
    )

    if name:
        keys.add(("name_brand", name, brand))

    return keys

# =========================================================
# 7. INGREDIENT SENSITIVITY FILTER
# =========================================================

# Terms treated as the same declared sensitivity. Only the fragrance
# group is listed, because it is the one verified in the catalogue.
SENSITIVITY_SYNONYMS = {
    "fragrance": ["fragrance", "parfum", "perfume"],
    "parfum": ["fragrance", "parfum", "perfume"],
    "perfume": ["fragrance", "parfum", "perfume"],
}


def _remove_free_of_wording(text, terms):
    """
    Remove wording that says a product is free of a term.

    Examples for the term "fragrance": "fragrance free", "no fragrance",
    "without added fragrance". Such wording means the product does not
    contain the ingredient, so it must not trigger an exclusion.
    """

    for term in terms:
        escaped = re.escape(term)

        text = re.sub(
            rf"\b{escaped}\s+free\b",
            " ",
            text,
        )
        text = re.sub(
            rf"\b(?:no|without)\s+(?:added\s+)?{escaped}\b",
            " ",
            text,
        )

    return re.sub(r"\s+", " ", text).strip()


def matches_sensitivities(product, sensitivities):
    """
    Exclude products containing declared sensitivities.

    Products with incomplete ingredient lists are excluded
    when the user has declared sensitivities.

    Matching is text-based. A declared "fragrance" also matches
    "parfum" and "perfume". Wording such as "fragrance free" does
    not count as containing the ingredient.
    """

    sensitivities = [
        normalize_text(item)
        for item in sensitivities
        if normalize_text(item)
    ]

    if not sensitivities:
        return True

    if not _get_value(
        product,
        "has_complete_ingredient_list",
        False,
    ):
        return False

    ingredient_names = []

    ingredients = _get_value(product, "ingredients", [])

    if isinstance(ingredients, list):

        for ingredient in ingredients:

            if isinstance(ingredient, dict):
                ingredient_names.extend([
                    ingredient.get("normalized_name", ""),
                    ingredient.get("original_name", ""),
                ])
            else:
                ingredient_names.append(str(ingredient))

    ingredient_names.append(
        _get_value(product, "raw_ingredients", "")
    )

    ingredient_text = normalize_text(
        " ".join(
            str(value or "")
            for value in ingredient_names
        )
    )

    for sensitivity in sensitivities:

        terms = SENSITIVITY_SYNONYMS.get(sensitivity, [sensitivity])

        cleaned_text = _remove_free_of_wording(
            ingredient_text,
            terms,
        )

        if any(
            contains_phrase(cleaned_text, term)
            for term in terms
        ):
            return False

    return True



# =========================================================
# 8. BUDGET AND CATALOGUE FILTERS
# =========================================================

def matches_budget(product, budget_min=None, budget_max=None):
    """Check whether a verified INR product fits the budget."""

    if budget_min is None and budget_max is None:
        return True

    if _get_value(product, "currency_status") != "verified_inr":
        return False

    price = _get_value(product, "price_inr")

    if price is None:
        return False

    try:
        price = float(price)
    except (ValueError, TypeError):
        return False

    if budget_min is not None and price < float(budget_min):
        return False

    if budget_max is not None and price > float(budget_max):
        return False

    return True


def matches_catalogue_mode(
    product,
    budget_min=None,
    budget_max=None,
    catalogue_mode="strict",
):
    """
    Determine product eligibility.

    STRICT:
        Only verified INR products are included.
        If a budget is set, products must fit it.

    EXPANDED:
        Verified INR products must still fit the budget.
        Unknown-currency products can also be included.
        Their price is not considered a verified budget match.
    """

    if catalogue_mode not in {"strict", "expanded"}:
        raise ValueError(
            "catalogue_mode must be 'strict' or 'expanded'."
        )

    currency_status = _get_value(
        product,
        "currency_status",
    )

    price = _get_value(product, "price_inr")

    # Verified INR products
    if currency_status == "verified_inr":

        if price is None:
            return False

        try:
            price = float(price)
        except (ValueError, TypeError):
            return False

        if budget_min is not None and price < float(budget_min):
            return False

        if budget_max is not None and price > float(budget_max):
            return False

        return True

    # Unknown-currency products
    if (
        catalogue_mode == "expanded"
        and currency_status == "unknown"
    ):
        return True

    return False


def matches_product_preferences(product, preferences):
    """Check whether a product matches selected product types."""

    if not preferences:
        return True

    display_type = get_display_product_type(product)

    normalized_preferences = {
        normalize_text(item)
        for item in preferences
    }

    return display_type in normalized_preferences


# =========================================================
# 9. CONCERN AND GOAL MATCHING
# =========================================================

def calculate_concern_match(product_text, concerns):

    matched = []

    for concern in concerns:

        keywords = find_keywords(CONCERN_KEYWORDS, concern)

        if any(
            contains_phrase(product_text, keyword)
            for keyword in keywords
        ):
            matched.append(concern)

    score = (
        len(matched) / len(concerns)
        if concerns
        else 0.0
    )

    return matched, score


def calculate_goal_match(product_text, goals):

    matched = []

    for goal in goals:

        keywords = find_keywords(GOAL_KEYWORDS, goal)

        if any(
            contains_phrase(product_text, keyword)
            for keyword in keywords
        ):
            matched.append(goal)

    score = (
        len(matched) / len(goals)
        if goals
        else 0.0
    )

    return matched, score


# =========================================================
# 10. TF-IDF SIMILARITY
# =========================================================

def calculate_tfidf_scores(profile_text, product_texts):
    """
    Calculate marketing-text similarity using TF-IDF.

    Ingredients are deliberately excluded from this calculation.
    """

    if not product_texts:
        return []

    if not profile_text or not profile_text.strip():
        return [0.0] * len(product_texts)

    documents = [profile_text] + product_texts

    try:

        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True,
        )

        matrix = vectorizer.fit_transform(documents)

        similarities = cosine_similarity(
            matrix[0:1],
            matrix[1:],
        ).flatten()

        return [
            float(score)
            for score in similarities
        ]

    except ValueError:

        logger.warning(
            "TF-IDF could not calculate similarities."
        )

        return [0.0] * len(product_texts)


# =========================================================
# 11. PROFILE TEXT
# =========================================================

def build_profile_text(profile):

    concerns = _parse_list(
        _get_value(profile, "skin_concerns", [])
    )

    goals = _parse_list(
        _get_value(profile, "skincare_goals", [])
    )

    skin_type = _get_value(profile, "skin_type", "")

    parts = [
        str(skin_type or ""),
        " ".join(str(item) for item in concerns),
        " ".join(str(item) for item in goals),
    ]

    return normalize_text(" ".join(parts))


# =========================================================
# 12. MAIN RECOMMENDATION ENGINE
# =========================================================

def get_recommendations(
    user_id,
    limit=10,
    catalogue_mode="strict",
):
    """
    Generate personalized and explainable recommendations.

    Parameters:
        user_id:
            Logged-in user's ID.

        limit:
            Maximum number of recommendations.

        catalogue_mode:
            "strict" or "expanded".

    Ranking priority:
        1. Number of directly matched concerns.
        2. Number of directly matched goals.
        3. Hybrid relevance score.
        4. TF-IDF similarity.

    Score formula:
        65% concern matching
        25% goal matching
        10% TF-IDF similarity
    """

    if catalogue_mode not in {"strict", "expanded"}:
        raise ValueError(
            "catalogue_mode must be 'strict' or 'expanded'."
        )

    profile = get_profile(user_id)

    if not profile:
        logger.info(
            "No skin profile found for user %s",
            user_id,
        )
        return []

    products = get_products_with_ingredient_details()

    if not products:
        return []

    concerns = _parse_list(
        _get_value(profile, "skin_concerns", [])
    )

    goals = _parse_list(
        _get_value(profile, "skincare_goals", [])
    )

    sensitivities = _parse_list(
        _get_value(profile, "ingredient_sensitivities", [])
    )

    preferences = _parse_list(
        _get_value(profile, "preferred_product_types", [])
    )

    budget_min = _get_value(profile, "budget_min")
    budget_max = _get_value(profile, "budget_max")

    # -----------------------------------------------------
    # STEP 1: FILTER ELIGIBLE PRODUCTS
    # -----------------------------------------------------

    eligible_products = []

    for record in products:

        if not is_facial_skincare_product(record):
            continue

        if not matches_catalogue_mode(
            record,
            budget_min=budget_min,
            budget_max=budget_max,
            catalogue_mode=catalogue_mode,
        ):
            continue

        if not matches_sensitivities(
            record,
            sensitivities,
        ):
            continue

        if not matches_product_preferences(
            record,
            preferences,
        ):
            continue

        eligible_products.append(record)

    if not eligible_products:
        return []

    # -----------------------------------------------------
    # STEP 2: PREPARE TEXT
    # -----------------------------------------------------

    marketing_texts = [
        get_product_marketing_text(record)
        for record in eligible_products
    ]

    profile_text = build_profile_text(profile)

    tfidf_scores = calculate_tfidf_scores(
        profile_text,
        marketing_texts,
    )

    # -----------------------------------------------------
    # STEP 3: CALCULATE SCORES
    # -----------------------------------------------------

    recommendations = []

    for index, record in enumerate(eligible_products):

        marketing_text = marketing_texts[index]

        matched_concerns, concern_score = (
            calculate_concern_match(
                marketing_text,
                concerns,
            )
        )

        matched_goals, goal_score = (
            calculate_goal_match(
                marketing_text,
                goals,
            )
        )

        tfidf_score = (
            tfidf_scores[index]
            if index < len(tfidf_scores)
            else 0.0
        )

        concern_count = len(matched_concerns)
        goal_count = len(matched_goals)

        hybrid_score = (
            0.65 * concern_score
            + 0.25 * goal_score
            + 0.10 * tfidf_score
        )

        # Exclude products supported only by very weak text similarity.
        if concern_count == 0 and goal_count == 0:
            if tfidf_score < 0.05:
                continue

        reasons = []

        if matched_concerns:
            reasons.append(
                "Product description matches these concerns: "
                + ", ".join(matched_concerns)
            )

        if matched_goals:
            reasons.append(
                "Product description mentions these goals: "
                + ", ".join(matched_goals)
            )

        if tfidf_score >= 0.05:
            reasons.append(
                "Additional similarity found in product marketing text."
            )

        if not reasons:
            continue

        # -------------------------------------------------
        # PRICE STATUS
        # -------------------------------------------------

        currency_status = _get_value(
            record,
            "currency_status",
        )

        price = _get_value(
            record,
            "price_inr",
        )

        if currency_status == "verified_inr":

            price_label = "Verified INR price"

            if budget_min is not None or budget_max is not None:
                budget_status = "within_budget"
            else:
                budget_status = "not_applicable"

        elif currency_status == "unknown":

            price_label = "Currency not verified"
            budget_status = "unverified"

        else:

            price_label = "Price unavailable"
            budget_status = "unavailable"

        # -------------------------------------------------
        # RECOMMENDATION RECORD
        # -------------------------------------------------

        recommendations.append({

            "product_id": _get_value(record, "id"),

            "product_name": _get_value(
                record,
                "product_name",
            ),

            "brand": _get_value(record, "brand"),

            "category": _get_value(record, "category"),

            "subcategory": _get_value(
                record,
                "subcategory",
            ),

            "original_subcategory": _get_value(
                record,
                "subcategory",
            ),

            "display_product_type": get_display_product_type(
                record
            ),

            "price_inr": price,

            "currency_status": currency_status,

            "price_label": price_label,

            "budget_status": budget_status,

            "original_price": _get_value(
                record,
                "original_price",
            ),

            "rating": _get_value(record, "rating"),

            "rating_count": _get_value(
                record,
                "rating_count",
            ),

            "product_url": _get_value(
                record,
                "product_url",
            ),

            "ingredients": _get_value(
                record,
                "ingredients",
                [],
            ),

            "has_complete_ingredient_list": _get_value(
                record,
                "has_complete_ingredient_list",
                False,
            ),

            "matched_concerns": matched_concerns,

            "matched_goals": matched_goals,

            "matched_concern_count": concern_count,

            "matched_goal_count": goal_count,

            "concern_match_score": round(
                concern_score,
                4,
            ),

            "goal_match_score": round(
                goal_score,
                4,
            ),

            "tfidf_similarity_score": round(
                tfidf_score,
                4,
            ),

            "hybrid_score": round(
                hybrid_score,
                4,
            ),

            "match_percentage": round(
                hybrid_score * 100,
                2,
            ),

            "reasons": reasons,
        })

    # -----------------------------------------------------
    # STEP 4: RANK RECOMMENDATIONS
    # -----------------------------------------------------

    recommendations.sort(
    key=lambda item: (
        item["hybrid_score"],
        item["matched_concern_count"],
        item["matched_goal_count"],
        item["tfidf_similarity_score"],
    ),
    reverse=True,
    )

    # -----------------------------------------------------
    # STEP 5: REMOVE DUPLICATES
    # -----------------------------------------------------

    final_recommendations = []

    seen_products = set()

    for recommendation in recommendations:

        duplicate_keys = get_product_dedup_keys(
            recommendation
        )

        if any(
            key in seen_products
            for key in duplicate_keys
        ):
            continue

        seen_products.update(duplicate_keys)

        final_recommendations.append(
            recommendation
        )

        if len(final_recommendations) >= max(1, int(limit)):
            break

    return final_recommendations