"""
Phase 2 — Script 2: Ingredient normalization and conservative matching.

Outputs:
  data/processed/ingredient_synonyms.csv
  data/processed/normalized_ingredients.csv
  data/processed/product_ingredients_normalized.csv
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (
    INGREDIENT_SYNONYMS_CSV,
    INGREDIENTS_CLEAN_CSV,
    NORMALIZED_INGREDIENTS_CSV,
    PROCESSED_DIR,
    PRODUCT_INGREDIENTS_CLEAN_CSV,
    PRODUCT_INGREDIENTS_NORMALIZED_CSV,
)

# Small verified synonym list only — do not expand aggressively
VERIFIED_SYNONYMS = [
    ("aqua", "water"),
    ("water", "aqua"),
    ("tocopherol", "vitamin e"),
    ("ascorbic acid", "vitamin c"),
    ("retinol", "vitamin a"),
    ("glycerin", "glycerine"),
    ("glycerine", "glycerin"),
    ("ci 77891", "titanium dioxide"),
    ("titanium dioxide", "ci 77891"),
    ("parfum", "fragrance"),
    ("fragrance", "parfum"),
]


def normalize_name(name: str) -> str:
    s = str(name).lower().strip()
    s = re.sub(r"\s+", " ", s)
    s = s.strip(" .,;:|/\\()[]{}\"'")
    return s


def build_synonym_table() -> pd.DataFrame:
    rows = [
        {"canonical_normalized": a, "synonym_normalized": b, "verified": True}
        for a, b in VERIFIED_SYNONYMS
    ]
    return pd.DataFrame(rows).drop_duplicates()


def main() -> int:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    for path in (INGREDIENTS_CLEAN_CSV, PRODUCT_INGREDIENTS_CLEAN_CSV):
        if not path.exists():
            print(f"ERROR: Missing cleaned file: {path}")
            print("Run scripts/01_download_and_clean.py first.")
            return 1

    cureskin = pd.read_csv(INGREDIENTS_CLEAN_CSV, low_memory=False)
    links = pd.read_csv(PRODUCT_INGREDIENTS_CLEAN_CSV, low_memory=False)

    master_rows = []
    lookup = {}  # normalized -> index in master_rows

    for _, r in cureskin.iterrows():
        inci = r.get("inci_name")
        display = r.get("display_name")
        if pd.isna(inci) or not str(inci).strip():
            continue
        norm = normalize_name(str(inci))
        row = {
            "inci_name": str(inci).strip(),
            "display_name": str(display).strip() if pd.notna(display) else None,
            "normalized_name": norm,
            "function": r.get("function") if pd.notna(r.get("function")) else None,
            "is_active": r.get("is_active") if pd.notna(r.get("is_active")) else None,
            "fa_trigger": r.get("fa_trigger") if pd.notna(r.get("fa_trigger")) else None,
            "comedogenic": r.get("comedogenic") if pd.notna(r.get("comedogenic")) else None,
            "fragrance": r.get("fragrance") if pd.notna(r.get("fragrance")) else None,
            "eu_allergen": r.get("eu_allergen") if pd.notna(r.get("eu_allergen")) else None,
            "alcohol_type": r.get("alcohol_type") if pd.notna(r.get("alcohol_type")) else None,
            "pregnancy_caution": r.get("pregnancy_caution") if pd.notna(r.get("pregnancy_caution")) else None,
            "product_count": r.get("product_count") if pd.notna(r.get("product_count")) else None,
            "source_dataset": "cureskin",
        }
        if norm not in lookup:
            lookup[norm] = len(master_rows)
            master_rows.append(row)
        if display and pd.notna(display):
            dnorm = normalize_name(str(display))
            if dnorm and dnorm not in lookup:
                lookup[dnorm] = lookup[norm]

    synonym_df = build_synonym_table()
    synonym_map = {}
    for _, s in synonym_df.iterrows():
        synonym_map[s["synonym_normalized"]] = s["canonical_normalized"]
        synonym_map[s["canonical_normalized"]] = s["canonical_normalized"]

    out_links = []
    exact_count = synonym_count = unmatched_count = 0

    for _, r in links.iterrows():
        original = r.get("original_name")
        if pd.isna(original) or not str(original).strip():
            continue
        original = str(original).strip()
        norm = normalize_name(original)

        match_status = "unmatched"
        master_idx = lookup.get(norm)

        if master_idx is not None:
            match_status = "exact"
            exact_count += 1
        else:
            canon = synonym_map.get(norm)
            if canon and canon in lookup:
                master_idx = lookup[canon]
                match_status = "synonym"
                synonym_count += 1
            else:
                if norm not in lookup:
                    lookup[norm] = len(master_rows)
                    master_rows.append({
                        "inci_name": None,
                        "display_name": original,
                        "normalized_name": norm,
                        "function": None,
                        "is_active": None,
                        "fa_trigger": None,
                        "comedogenic": None,
                        "fragrance": None,
                        "eu_allergen": None,
                        "alcohol_type": None,
                        "pregnancy_caution": None,
                        "product_count": None,
                        "source_dataset": r.get("source_dataset"),
                    })
                master_idx = lookup[norm]
                match_status = "unmatched"
                unmatched_count += 1

        out_links.append({
            "source_dataset": r.get("source_dataset"),
            "source_product_id": r.get("source_product_id"),
            "original_name": original,
            "normalized_name": master_rows[master_idx]["normalized_name"],
            "ingredient_position": r.get("ingredient_position"),
            "match_status": match_status,
        })

    master_df = pd.DataFrame(master_rows).drop_duplicates(subset=["normalized_name"], keep="first")
    links_df = pd.DataFrame(out_links)

    synonym_df.to_csv(INGREDIENT_SYNONYMS_CSV, index=False)
    master_df.to_csv(NORMALIZED_INGREDIENTS_CSV, index=False)
    links_df.to_csv(PRODUCT_INGREDIENTS_NORMALIZED_CSV, index=False)

    print(f"Master ingredients: {len(master_df)}")
    print(f"Product-ingredient links: {len(links_df)}")
    print(f"  exact matches: {exact_count}")
    print(f"  synonym matches: {synonym_count}")
    print(f"  unmatched (retained): {unmatched_count}")
    print(f"Wrote {INGREDIENT_SYNONYMS_CSV}")
    print(f"Wrote {NORMALIZED_INGREDIENTS_CSV}")
    print(f"Wrote {PRODUCT_INGREDIENTS_NORMALIZED_CSV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
