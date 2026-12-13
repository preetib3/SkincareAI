"""
Application settings and configuration.
Central place for paths, constants and environment variables.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

# Project root (SkincareAI/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{BASE_DIR / 'data' / 'skincare.db'}"
)

# Ensure data directories exist
(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
(BASE_DIR / "data" / "raw").mkdir(parents=True, exist_ok=True)
(BASE_DIR / "data" / "processed").mkdir(parents=True, exist_ok=True)

# Authentication
# bcrypt work factor (higher = slower but more secure). 12 is a good default.
BCRYPT_ROUNDS = 12

# Session keys used in st.session_state
SESSION_USER_ID = "user_id"
SESSION_USER_EMAIL = "user_email"
SESSION_USER_NAME = "user_name"
SESSION_LOGGED_IN = "logged_in"

# ---------------------------------------------------------------------------
# Phase 2 — Dataset paths
# ---------------------------------------------------------------------------
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# Nykaa
NYKAA_PRODUCTS_CSV = RAW_DIR / "nykaa" / "nykaa_products.csv"
NYKAA_INGREDIENTS_CSV = RAW_DIR / "nykaa" / "nykaa_product_ingredients.csv"
NYKAA_README = RAW_DIR / "nykaa" / "README.md"

# E-commerce cosmetics
ECOM_XLSX = RAW_DIR / "ecommerce_cosmetics" / "ecommerce_cosmetic_dataset.xlsx"
ECOM_SHEET = "E-commerce  cosmetic dataset"

# CureSkin ingredient flags
CURESKIN_FLAGS_CSV = RAW_DIR / "cureskin" / "ingredient-flags.csv"

# Processed outputs
PRODUCTS_CLEAN_CSV = PROCESSED_DIR / "products_clean.csv"
INGREDIENTS_CLEAN_CSV = PROCESSED_DIR / "ingredients_clean.csv"
PRODUCT_INGREDIENTS_CLEAN_CSV = PROCESSED_DIR / "product_ingredients_clean.csv"
CLEANING_REPORT_JSON = PROCESSED_DIR / "cleaning_report.json"
DATASET_AUDIT_JSON = PROCESSED_DIR / "dataset_audit.json"

INGREDIENT_SYNONYMS_CSV = PROCESSED_DIR / "ingredient_synonyms.csv"
NORMALIZED_INGREDIENTS_CSV = PROCESSED_DIR / "normalized_ingredients.csv"
PRODUCT_INGREDIENTS_NORMALIZED_CSV = PROCESSED_DIR / "product_ingredients_normalized.csv"


# ---------------------------------------------------------------------------
# Phase 5 — RAG and AI Assistant configuration
# ---------------------------------------------------------------------------

# Knowledge documents
KNOWLEDGE_DIR = BASE_DIR / "data" / "knowledge"

# ChromaDB persistent vector database
CHROMA_DIR = BASE_DIR / "data" / "chroma_db"
CHROMA_COLLECTION_NAME = "skincare_knowledge"

# Sentence Transformers embedding model
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Ollama local language model
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL_NAME = os.getenv(
    "OLLAMA_MODEL_NAME",
    "qwen2.5:3b"
)

# RAG retrieval settings
RAG_TOP_K = 3
RAG_MAX_CONTEXT_CHARS = 6000
