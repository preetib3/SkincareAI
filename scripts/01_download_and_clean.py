"""
Phase 2 — Script 1: Dataset inspection and cleaning.

Despite the filename, this script does NOT download anything from the internet.
It inspects local raw files, cleans them, and writes processed CSVs + reports.

Outputs:
  data/processed/products_clean.csv
  data/processed/ingredients_clean.csv
  data/processed/product_ingredients_clean.csv
  data/processed/dataset_audit.json
  data/processed/cleaning_report.json
"""

from __future__ import annotations
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (
    CLEANING_REPORT_JSON,
    CURESKIN_FLAGS_CSV,
    DATASET_AUDIT_JSON,
    ECOM_SHEET,
    ECOM_XLSX,
    INGREDIENTS_CLEAN_CSV,
    NYKAA_INGREDIENTS_CSV,
    NYKAA_PRODUCTS_CSV,
    NYKAA_README,
    PROCESSED_DIR,
    PRODUCT_INGREDIENTS_CLEAN_CSV,
    PRODUCTS_CLEAN_CSV,
)

SKINCARE_KEYWORDS = [
    "cleanser", "face wash", "facewash", "moisturizer", "moisturiser",
    "serum", "toner", "sunscreen", "spf", "mask", "face mask",
    "eye cream", "eye treatment", "face oil", "facial oil",
    "essence", "ampoule", "treatment", "exfoliant", "scrub",
    "skincare", "skin care", "face cream", "night cream", "day cream",
    "spot", "acne", "brightening", "hydrating", "anti-aging", "anti ageing",
]

EXCLUDE_KEYWORDS = [
    "makeup", "make-up", "lipstick", "foundation", "mascara", "eyeliner",
    "perfume", "fragrance", "hair", "shampoo", "conditioner", "body lotion",
    "body wash", "bodycare", "body care", "nail", "deodorant",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _nullify(value: Any) -> Any:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, str):
        s = value.strip()
        if s == "" or s.lower() in {"nan", "none", "null", "n/a", "na", "-"}:
            return None
        return s
    return value


def _clean_text(value: Any) -> Optional[str]:
    v = _nullify(value)
    if v is None:
        return None
    return re.sub(r"\s+", " ", str(v)).strip()


def _to_float(value: Any) -> Optional[float]:
    v = _nullify(value)
    if v is None:
        return None
    try:
        return float(str(v).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _to_int(value: Any) -> Optional[int]:
    f = _to_float(value)
    if f is None:
        return None
    try:
        return int(f)
    except (ValueError, TypeError):
        return None


def _valid_url(value: Any) -> Optional[str]:
    v = _clean_text(value)
    if v is None:
        return None
    try:
        parsed = urlparse(v)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            return v
    except Exception:
        return None
    return None


def _is_skincare_row(category: Any, subcategory: Any, product_name: Any) -> bool:
    text = " ".join(
        str(x).lower() for x in (category, subcategory, product_name) if _nullify(x)
    )
    if any(ex in text for ex in EXCLUDE_KEYWORDS):
        if "skincare" in text or "skin care" in text:
            pass
        else:
            return False
    return any(kw in text for kw in SKINCARE_KEYWORDS) or (
        str(category).strip().lower() in {"skincare", "skin care"}
    )


def _standardize_subcategory(category: Any, subcategory: Any, product_name: Any) -> Optional[str]:
    text = " ".join(
        str(x).lower() for x in (category, subcategory, product_name) if _nullify(x)
    )
    mapping = [
        ("sunscreen", "sunscreen"),
        ("spf", "sunscreen"),
        ("cleanser", "cleanser"),
        ("face wash", "cleanser"),
        ("facewash", "cleanser"),
        ("moisturizer", "moisturizer"),
        ("moisturiser", "moisturizer"),
        ("serum", "serum"),
        ("toner", "toner"),
        ("mask", "mask"),
        ("eye", "eye treatment"),
        ("face oil", "face oil"),
        ("facial oil", "face oil"),
        ("essence", "essence"),
        ("ampoule", "serum"),
        ("exfoliant", "exfoliant"),
        ("scrub", "exfoliant"),
    ]
    for key, label in mapping:
        if key in text:
            return label
    sub = _clean_text(subcategory)
    return sub.lower() if sub else None


def _file_info(path: Path) -> dict:
    return {
        "path": str(path),
        "exists": path.exists(),
        "size_bytes": path.stat().st_size if path.exists() else None,
    }


def _series_missing(df: pd.DataFrame) -> dict:
    return {col: int(df[col].isna().sum()) for col in df.columns}


# ---------------------------------------------------------------------------
# Inspection
# ---------------------------------------------------------------------------

def inspect_all() -> dict:
    audit: dict = {"status": "OK"}

    # Nykaa products
    info = _file_info(NYKAA_PRODUCTS_CSV)
    if NYKAA_PRODUCTS_CSV.exists():
        df = pd.read_csv(NYKAA_PRODUCTS_CSV, low_memory=False)
        info.update({
            "rows": len(df),
            "columns": list(df.columns),
            "dtypes": {c: str(df[c].dtype) for c in df.columns},
            "missing_values": _series_missing(df),
            "duplicate_rows": int(df.duplicated().sum()),
            "duplicate_product_id": int(df["product_id"].duplicated().sum()) if "product_id" in df.columns else None,
            "missing_ingredients": int(df["ingredients"].isna().sum()) if "ingredients" in df.columns else None,
            "missing_price": int(df["price"].isna().sum()) if "price" in df.columns else None,
        })
        if "price" in df.columns:
            prices = pd.to_numeric(df["price"], errors="coerce")
            info["price_stats"] = {
                "min": float(prices.min()) if prices.notna().any() else None,
                "max": float(prices.max()) if prices.notna().any() else None,
                "mean": float(prices.mean()) if prices.notna().any() else None,
            }
            # Suspicious outliers: beyond 1st–99th percentile (report only, do not delete)
            if prices.notna().sum() > 10:
                lo, hi = prices.quantile(0.01), prices.quantile(0.99)
                outliers = int(((prices < lo) | (prices > hi)).sum())
                info["suspicious_price_outliers"] = outliers
                info["price_percentile_1"] = float(lo)
                info["price_percentile_99"] = float(hi)
        if "brand" in df.columns:
            info["unique_brands"] = int(df["brand"].nunique())
        if "listing_category" in df.columns:
            info["listing_category_counts"] = df["listing_category"].value_counts().head(20).to_dict()
    else:
        info["error"] = f"Missing file. Expected at: {NYKAA_PRODUCTS_CSV}"
    audit["nykaa_products"] = info

    # Nykaa ingredients
    info = _file_info(NYKAA_INGREDIENTS_CSV)
    if NYKAA_INGREDIENTS_CSV.exists():
        df = pd.read_csv(NYKAA_INGREDIENTS_CSV, low_memory=False)
        info.update({
            "rows": len(df),
            "columns": list(df.columns),
            "dtypes": {c: str(df[c].dtype) for c in df.columns},
            "missing_values": _series_missing(df),
            "duplicate_rows": int(df.duplicated().sum()),
        })
    else:
        info["error"] = f"Missing file. Expected at: {NYKAA_INGREDIENTS_CSV}"
    audit["nykaa_product_ingredients"] = info

    # E-commerce
    info = _file_info(ECOM_XLSX)
    if ECOM_XLSX.exists():
        df = pd.read_excel(ECOM_XLSX, sheet_name=ECOM_SHEET)
        info.update({
            "rows": len(df),
            "columns": list(df.columns),
            "dtypes": {c: str(df[c].dtype) for c in df.columns},
            "missing_values": _series_missing(df),
            "duplicate_rows": int(df.duplicated().sum()),
            "missing_price": int(df["price"].isna().sum()) if "price" in df.columns else None,
            "missing_ingredients": int(df["ingredients"].isna().sum()) if "ingredients" in df.columns else None,
        })
        if "category" in df.columns:
            info["category_counts"] = df["category"].value_counts().head(30).to_dict()
        if "subcategory" in df.columns:
            info["subcategory_counts"] = df["subcategory"].value_counts().head(30).to_dict()
        if "country" in df.columns:
            info["country_counts"] = df["country"].value_counts().to_dict()
        if "price" in df.columns:
            prices = pd.to_numeric(df["price"], errors="coerce")
            info["price_stats"] = {
                "min": float(prices.min()) if prices.notna().any() else None,
                "max": float(prices.max()) if prices.notna().any() else None,
                "mean": float(prices.mean()) if prices.notna().any() else None,
            }
            if prices.notna().sum() > 10:
                lo, hi = prices.quantile(0.01), prices.quantile(0.99)
                info["suspicious_price_outliers"] = int(((prices < lo) | (prices > hi)).sum())
    else:
        info["error"] = f"Missing file. Expected at: {ECOM_XLSX}"
    audit["ecommerce_cosmetics"] = info

    # CureSkin
    info = _file_info(CURESKIN_FLAGS_CSV)
    if CURESKIN_FLAGS_CSV.exists():
        df = pd.read_csv(CURESKIN_FLAGS_CSV, low_memory=False)
        info.update({
            "rows": len(df),
            "columns": list(df.columns),
            "dtypes": {c: str(df[c].dtype) for c in df.columns},
            "missing_values": _series_missing(df),
            "duplicate_rows": int(df.duplicated().sum()),
            "duplicate_inci_name": int(df["inci_name"].duplicated().sum()) if "inci_name" in df.columns else None,
        })
    else:
        info["error"] = f"Missing file. Expected at: {CURESKIN_FLAGS_CSV}"
    audit["cureskin_ingredient_flags"] = info
    audit["nykaa_readme"] = _file_info(NYKAA_README)
    return audit


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------

def clean_nykaa() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    products_raw = pd.read_csv(NYKAA_PRODUCTS_CSV, low_memory=False)
    ingredients_raw = pd.read_csv(NYKAA_INGREDIENTS_CSV, low_memory=False)

    report = {
        "source": "nykaa",
        "input_product_rows": len(products_raw),
        "input_ingredient_link_rows": len(ingredients_raw),
    }

    rows = []
    for _, r in products_raw.iterrows():
        pid = _clean_text(r.get("product_id"))
        name = _clean_text(r.get("product_name"))
        if not pid or not name:
            continue
        price = _to_float(r.get("price"))
        raw_ing = _clean_text(r.get("ingredients"))
        rows.append({
            "source_dataset": "nykaa",
            "source_product_id": str(pid),
            "product_name": name,
            "brand": _clean_text(r.get("brand")),
            "category": "skincare",
            "subcategory": _standardize_subcategory(
                r.get("listing_category"), r.get("category_path"), name
            ),
            "description": None,
            "original_price": price,
            "price_inr": price,
            "currency_status": "verified_inr",
            "size": _clean_text(r.get("size")),
            "rating": _to_float(r.get("rating")),
            "rating_count": _to_int(r.get("rating_count")),
            "product_url": _valid_url(r.get("url")),
            "raw_ingredients": raw_ing,
            "how_to_use": _clean_text(r.get("how_to_use")),
            "country_of_origin": _clean_text(r.get("country_of_origin")),
            "has_complete_ingredient_list": bool(raw_ing),
        })

    products = pd.DataFrame(rows)
    before = len(products)
    products = products.drop_duplicates(subset=["source_dataset", "source_product_id"], keep="first")
    report["products_duplicates_removed"] = before - len(products)
    report["products_output"] = len(products)

    link_rows = []
    for _, r in ingredients_raw.iterrows():
        pid = _clean_text(r.get("product_id"))
        ing = _clean_text(r.get("ingredient"))
        if not pid or not ing:
            continue
        link_rows.append({
            "source_dataset": "nykaa",
            "source_product_id": str(pid),
            "original_name": ing,
            "ingredient_position": _to_int(r.get("position")),
        })
    links = pd.DataFrame(link_rows)
    report["ingredient_links_output"] = len(links)
    return products, links, report


def clean_ecommerce() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    df = pd.read_excel(ECOM_XLSX, sheet_name=ECOM_SHEET)
    report = {"source": "ecommerce_cosmetics", "input_rows": len(df)}

    mask = df.apply(
        lambda r: _is_skincare_row(r.get("category"), r.get("subcategory"), r.get("product_name")),
        axis=1,
    )
    skincare = df.loc[mask].copy()
    report["excluded_non_skincare"] = int((~mask).sum())
    report["skincare_rows"] = len(skincare)

    rows = []
    for idx, r in skincare.iterrows():
        name = _clean_text(r.get("product_name"))
        if not name:
            continue
        url = _valid_url(r.get("title_href"))
        if url:
            source_id = "url_" + hashlib.sha256(
        url.strip().encode("utf-8")
    ).hexdigest()
        else:
            source_id = f"ecom_row_{idx}"
        price = _to_float(r.get("price"))
        country = _clean_text(r.get("country"))
        raw_ing = _clean_text(r.get("ingredients"))

        # Never assume INR for this dataset
        currency_status = "unknown"
        price_inr = None

        rows.append({
            "source_dataset": "ecommerce_cosmetics",
            "source_product_id": str(source_id),
            "product_name": name,
            "brand": _clean_text(r.get("brand")),
            "category": "skincare",
            "subcategory": _standardize_subcategory(
                r.get("category"), r.get("subcategory"), name
            ),
            "description": None,
            "original_price": price,
            "price_inr": price_inr,
            "currency_status": currency_status,
            "size": _clean_text(r.get("size")),
            "rating": _to_float(r.get("rating")),
            "rating_count": _to_int(r.get("noofratings")),
            "product_url": url,
            "raw_ingredients": raw_ing,
            "how_to_use": None,
            "country_of_origin": country,
            "has_complete_ingredient_list": bool(raw_ing),
        })

    products = pd.DataFrame(rows)
    before = len(products)
    if len(products) > 0:
        products["_dedup_key"] = products.apply(
            lambda r: r["product_url"] if r.get("product_url") else f"{r.get('product_name','')}|{r.get('brand','')}",
            axis=1,
        )
        products = products.drop_duplicates(subset=["_dedup_key"], keep="first")
        products = products.drop(columns=["_dedup_key"], errors="ignore")
    report["duplicates_removed"] = before - len(products)
    report["products_output"] = len(products)

    link_rows = []
    for _, r in products.iterrows():
        raw = r.get("raw_ingredients")
        if not raw:
            continue
        parts = re.split(r"[,;|/]", str(raw))
        for pos, part in enumerate(parts, start=1):
            name = _clean_text(part)
            if not name:
                continue
            link_rows.append({
                "source_dataset": "ecommerce_cosmetics",
                "source_product_id": r["source_product_id"],
                "original_name": name,
                "ingredient_position": pos,
            })
    links = pd.DataFrame(link_rows)
    report["ingredient_links_output"] = len(links)
    return products, links, report


def clean_cureskin() -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(CURESKIN_FLAGS_CSV, low_memory=False)
    report = {"source": "cureskin", "input_rows": len(df)}

    def _bool_or_none(v):
        v = _nullify(v)
        if v is None:
            return None
        if isinstance(v, bool):
            return v
        s = str(v).strip().lower()
        if s in {"1", "true", "yes", "y"}:
            return True
        if s in {"0", "false", "no", "n"}:
            return False
        return None

    rows = []
    for _, r in df.iterrows():
        inci = _clean_text(r.get("inci_name"))
        if not inci:
            continue
        rows.append({
            "inci_name": inci,
            "display_name": _clean_text(r.get("display_name")),
            "normalized_name": inci.lower().strip(),
            "function": _clean_text(r.get("function")),
            "is_active": _bool_or_none(r.get("is_active")),
            "fa_trigger": _bool_or_none(r.get("fa_trigger")),
            "comedogenic": _bool_or_none(r.get("comedogenic")),
            "fragrance": _bool_or_none(r.get("fragrance")),
            "eu_allergen": _bool_or_none(r.get("eu_allergen")),
            "alcohol_type": _clean_text(r.get("alcohol_type")),
            "pregnancy_caution": _bool_or_none(r.get("pregnancy_caution")),
            "product_count": _to_int(r.get("product_count")),
            "source_dataset": "cureskin",
        })

    ingredients = pd.DataFrame(rows)
    before = len(ingredients)
    ingredients = ingredients.drop_duplicates(subset=["inci_name"], keep="first")
    report["duplicates_removed"] = before - len(ingredients)
    report["ingredients_output"] = len(ingredients)
    return ingredients, report


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    required = [NYKAA_PRODUCTS_CSV, NYKAA_INGREDIENTS_CSV, ECOM_XLSX, CURESKIN_FLAGS_CSV]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        print("ERROR: Required raw dataset file(s) not found:")
        for m in missing:
            print(f"  - {m}")
        print("\nPlace the files at the paths above and re-run.")
        audit = {"status": "FAILED", "missing_files": missing, "nykaa_readme": _file_info(NYKAA_README)}
        DATASET_AUDIT_JSON.write_text(json.dumps(audit, indent=2), encoding="utf-8")
        return 1

    print("=== Inspection ===")
    audit = inspect_all()
    DATASET_AUDIT_JSON.write_text(json.dumps(audit, indent=2, default=str), encoding="utf-8")
    print(f"  Nykaa products: {audit['nykaa_products'].get('rows')}")
    print(f"  Nykaa ingredient links: {audit['nykaa_product_ingredients'].get('rows')}")
    print(f"  E-commerce rows: {audit['ecommerce_cosmetics'].get('rows')}")
    print(f"  CureSkin ingredients: {audit['cureskin_ingredient_flags'].get('rows')}")
    print(f"  Audit written: {DATASET_AUDIT_JSON}")

    print("\n=== Cleaning ===")
    print("Cleaning Nykaa...")
    nykaa_products, nykaa_links, nykaa_report = clean_nykaa()
    print("Cleaning e-commerce cosmetics...")
    ecom_products, ecom_links, ecom_report = clean_ecommerce()
    print("Cleaning CureSkin ingredient flags...")
    ingredients, cureskin_report = clean_cureskin()

    products = pd.concat([nykaa_products, ecom_products], ignore_index=True)
    links = pd.concat([nykaa_links, ecom_links], ignore_index=True)

    products.to_csv(PRODUCTS_CLEAN_CSV, index=False)
    ingredients.to_csv(INGREDIENTS_CLEAN_CSV, index=False)
    links.to_csv(PRODUCT_INGREDIENTS_CLEAN_CSV, index=False)

    report = {
        "status": "OK",
        "nykaa": nykaa_report,
        "ecommerce_cosmetics": ecom_report,
        "cureskin": cureskin_report,
        "totals": {
            "products": len(products),
            "ingredient_master_rows": len(ingredients),
            "product_ingredient_links": len(links),
        },
        "output_files": {
            "products_clean": str(PRODUCTS_CLEAN_CSV),
            "ingredients_clean": str(INGREDIENTS_CLEAN_CSV),
            "product_ingredients_clean": str(PRODUCT_INGREDIENTS_CLEAN_CSV),
        },
    }
    CLEANING_REPORT_JSON.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    print(f"\nProducts written: {len(products)}")
    print(f"Ingredient master written: {len(ingredients)}")
    print(f"Product-ingredient links written: {len(links)}")
    print(f"Cleaning report: {CLEANING_REPORT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
