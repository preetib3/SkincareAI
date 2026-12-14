# SkincareAI

**Personalized skincare product recommendations with a retrieval-augmented AI assistant.**
WAISE AIML final project (Nirmaan Organization, Pune).

SkincareAI lets a user create a skin profile, get facial skincare products that respect their skin concerns, goals, ingredient sensitivities and budget, and ask general skincare questions answered only from a curated knowledge base.

> Educational project. It does not diagnose skin conditions or replace a dermatologist.

## Features

- **Secure accounts:** registration and login with bcrypt-hashed passwords; server-side session tokens (stored only as SHA-256 hashes, 7-day expiry); protected pages.
- **Skin profile:** skin type, up to 10 concerns, ingredient sensitivities, goals, preferred product types and budget, all validated.
- **Hybrid recommendation engine:**
  - Hard filters first: facial product type, budget and currency status, declared sensitivities (e.g. "fragrance" also excludes Parfum and Perfume), preferred product types.
  - Ranking: `0.65 × concern match + 0.25 × goal match + 0.10 × TF-IDF cosine similarity`.
  - Every result explains which concerns and goals it matched; duplicates are removed.
  - **Strict mode** shows only verified INR prices within budget; **Expanded mode** also shows products with unverified currency, clearly labelled.
- **RAG AI assistant:**
  - Knowledge base embedded with `all-MiniLM-L6-v2` and stored in ChromaDB.
  - Morning and evening routines and skin-type definitions are extracted directly from the source.
  - Other questions are answered by a local `qwen2.5:3b` model through Ollama; only sentences found in the retrieved sources are kept, otherwise the assistant abstains.

## Tech stack

Python 3.13 · Streamlit · SQLite + SQLAlchemy · bcrypt · pandas · NumPy · scikit-learn · sentence-transformers · PyTorch (CPU) · ChromaDB · Ollama (qwen2.5:3b)

## Data

| Source | Records | Use |
|---|---|---|
| Nykaa Beauty Products with Ingredients and Prices (free sample, [Direct Dataset](https://directdataset.com/datasets/nykaa-beauty-products-ingredients)) | 100 products | Verified INR prices and full ingredient lists |
| E-commerce cosmetics dataset | 12,615 rows, 2,565 skincare products kept | Wider catalogue; currency not verified |
| CureSkin ingredient flags | 1,499 ingredients | Ingredient reference (fragrance, allergen and other flags) |

Integrated database: 2,665 products, 8,263 ingredients, 60,567 product–ingredient links.

## Project structure

```
app.py                 Home page (Streamlit entry point)
pages/                 Login, Skin Profile, Recommendations, AI Assistant
auth/                  Password hashing, sessions, browser cookie, page guards
services/              Profile, product and recommendation logic
rag/                   Document loader, chunker, embedder, vector store, assistant
database/              SQLAlchemy models and engine
config/settings.py     Paths, model names and retrieval settings
scripts/               Data pipeline (01–05), index rebuild (16) and tests
data/                  Raw and processed datasets, SQLite DB, ChromaDB index, knowledge base
notebooks/             Exploration, preprocessing, recommender, embeddings, RAG and evaluation
```

## Run locally

```bash
git clone https://github.com/preetib3/SkincareAI.git
cd SkincareAI
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# For the AI assistant's general answers: install Ollama from https://ollama.com, then
ollama pull qwen2.5:3b

streamlit run app.py
```

Open http://localhost:8501, register an account, create your skin profile, then open Recommendations or AI Assistant.

The repository already includes the prepared database (`data/skincare.db`, no user accounts) and the knowledge index (`data/chroma_db`). To rebuild them from the raw data:

```bash
python scripts/01_download_and_clean.py
python scripts/02_normalize_ingredients.py
python scripts/03_seed_database.py
python scripts/16_rebuild_knowledge_index.py
```

## Tests

```bash
python scripts/07_test_recommendations.py
python scripts/18_test_keyword_mapping.py
python scripts/15_test_ai_assistant.py
python scripts/17_test_routine_routing.py
python scripts/10_test_chunker.py
```

## Results (60 synthetic profiles)

- 0 recommendations broke a user's budget, sensitivity or product-type preference.
- Expanded mode: 98% of top-5 products matched a stated concern or goal.
- Answer verifier: accepted 15/15 sentences from the knowledge base and rejected 15/15 fabricated claims.
- Assistant routing: 20/24 test questions handled correctly.

Full method and results are in the project report.

## Limitations

- Only 54 facial products have verified INR prices, so Strict mode often returns fewer than 5 products.
- The datasets contain no product descriptions, so matching uses product names, brands and categories.
- Skin type has little effect on ranking.
- Questions that mention a skin type (e.g. "moisturizer for oily skin") return that skin type's definition.
- In the online demo, Ollama is not available, so only routine and skin-type questions are answered there; run locally for the full assistant. New accounts may be lost when the hosted app restarts.

## Live demo

[https://skincareairecom.streamlit.app/]
