import json
import argparse
import random
from pathlib import Path

import chromadb
import ollama

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "data/processed/recipes_cleaned.json"
DB_PATH = BASE_DIR / "data/chroma_db"

MODEL = "qwen3-embedding:0.6b"
COLLECTION = "pantrymate_recipes"
BATCH_SIZE = 16

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int, default=100)
args = parser.parse_args()

with open(DATA_FILE, encoding="utf-8") as f:
    recipes = json.load(f)

# Xáo trộn để lấy mẫu đa dạng khi kiểm thử
random.Random(42).shuffle(recipes)

if args.limit > 0:
    recipes = recipes[:args.limit]

client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = client.get_or_create_collection(
    name=COLLECTION,
    embedding_function=None,
    configuration={
        "hnsw": {"space": "cosine"}
    }
)

print(f"Recipes to process: {len(recipes)}")

for start in range(0, len(recipes), BATCH_SIZE):

    batch = recipes[start:start + BATCH_SIZE]

    # Bỏ qua các công thức đã có vector
    existing = set(
        collection.get(
            ids=[r["id"] for r in batch]
        )["ids"]
    )

    batch = [
        r for r in batch
        if r["id"] not in existing
    ]

    if not batch:
        continue

    texts = []
    documents = []
    metadatas = []
    ids = []

    for recipe in batch:

        ingredients = "\n".join(recipe["ingredients"])

        text = (
            f"Recipe: {recipe['name']}\n"
            f"Category: {recipe.get('category') or ''}\n"
            f"Ingredients:\n{ingredients}"
        )

        texts.append(text)

        documents.append(
            json.dumps(recipe, ensure_ascii=False)
        )

        metadatas.append({
            "name": recipe["name"],
            "sourceUrl": recipe.get("sourceUrl") or "",
            "license": recipe["license"]
        })

        ids.append(recipe["id"])

    response = ollama.embed(
        model=MODEL,
        input=texts
    )

    collection.upsert(
        ids=ids,
        embeddings=response.embeddings,
        documents=documents,
        metadatas=metadatas
    )

    print(f"Indexed recipes: {collection.count()}")

print("========== INGESTION COMPLETE ==========")
print(f"Total indexed: {collection.count()}")
print(f"Database: {DB_PATH}")
