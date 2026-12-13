"""
SkincareAI - Goal and concern keyword mapping tests.

Checks that every value the profile form allows has a keyword mapping,
that underscored names such as "fine_lines" are found, and that the
matching functions detect product text for each allowed value.

These tests use no database and no model. They need the project's
dependencies to be installed (scikit-learn and SQLAlchemy).

Run from the project root:
    python scripts\\18_test_keyword_mapping.py
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.profile_service import ALLOWED_CONCERNS, ALLOWED_GOALS
from services.recommendation_service import (
    CONCERN_KEYWORDS,
    GOAL_KEYWORDS,
    calculate_concern_match,
    calculate_goal_match,
    find_keywords,
    normalize_text,
)


def _normalized_keys(table):
    return {normalize_text(key) for key in table}


class TestAllowedValuesHaveMappings(unittest.TestCase):

    def test_every_allowed_goal_has_a_keyword_mapping(self):
        missing = sorted(
            goal for goal in ALLOWED_GOALS
            if normalize_text(goal) not in _normalized_keys(GOAL_KEYWORDS)
        )
        self.assertEqual(missing, [], f"Goals without mapping: {missing}")

    def test_every_allowed_concern_has_a_keyword_mapping(self):
        missing = sorted(
            concern for concern in ALLOWED_CONCERNS
            if normalize_text(concern) not in _normalized_keys(CONCERN_KEYWORDS)
        )
        self.assertEqual(missing, [], f"Concerns without mapping: {missing}")

    def test_every_mapping_has_at_least_one_keyword(self):
        for table in (GOAL_KEYWORDS, CONCERN_KEYWORDS):
            for key, phrases in table.items():
                with self.subTest(key=key):
                    self.assertTrue(phrases, f"{key} has no keywords")


class TestFindKeywords(unittest.TestCase):

    def test_underscored_key_is_found(self):
        phrases = find_keywords(CONCERN_KEYWORDS, "fine_lines")
        self.assertIn("wrinkles", phrases)

    def test_underscored_goal_is_found(self):
        phrases = find_keywords(GOAL_KEYWORDS, "oil_balance")
        self.assertIn("excess oil", phrases)

    def test_unknown_name_falls_back_to_itself(self):
        self.assertEqual(
            find_keywords(GOAL_KEYWORDS, "not_a_goal"),
            ["not a goal"],
        )


class TestGoalMatching(unittest.TestCase):

    CASES = [
        ("oil_balance", "Helps control oil and reduce excess oil"),
        ("blemish_care", "Targets blemishes and breakouts"),
        ("even_looking_tone", "Brightening serum for an even skin tone"),
        ("gentle_routine", "A gentle, fragrance free cleanser"),
        ("sun_protection", "SPF 50 broad spectrum sunscreen"),
        ("smooth_texture", "Exfoliating serum that smooths rough texture"),
        ("hydration", "Hydrating formula for dry skin"),
    ]

    def test_each_allowed_goal_matches_relevant_product_text(self):
        for goal, text in self.CASES:
            with self.subTest(goal=goal):
                matched, _ = calculate_goal_match(text, [goal])
                self.assertEqual(matched, [goal])

    def test_goal_does_not_match_unrelated_text(self):
        matched, _ = calculate_goal_match(
            "Targets blemishes and breakouts",
            ["gentle_routine"],
        )
        self.assertEqual(matched, [])

    def test_goal_score_is_fraction_matched(self):
        matched, score = calculate_goal_match(
            "Targets blemishes and breakouts",
            ["blemish_care", "sun_protection"],
        )
        self.assertEqual(matched, ["blemish_care"])
        self.assertEqual(score, 0.5)


class TestConcernMatching(unittest.TestCase):

    def test_underscored_concerns_match(self):
        matched, _ = calculate_concern_match(
            "Reduces the look of wrinkles",
            ["fine_lines"],
        )
        self.assertEqual(matched, ["fine_lines"])

        matched, _ = calculate_concern_match(
            "Improves rough texture",
            ["uneven_texture"],
        )
        self.assertEqual(matched, ["uneven_texture"])

    def test_single_word_concern_still_matches(self):
        matched, _ = calculate_concern_match(
            "Targets breakouts",
            ["acne"],
        )
        self.assertEqual(matched, ["acne"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
