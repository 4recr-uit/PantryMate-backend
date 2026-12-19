import json
import math
from pathlib import Path

import chromadb
import ollama

from services.ingredient_matcher import normalize_name
from services.recipe_ranker import (
    rank_recipe,
    select_diverse_recipes
)


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    BASE_DIR / "data/processed/recipes_normalized_vi.json"
)

DB_PATH = BASE_DIR / "data/chroma_db"

EMBEDDING_MODEL = "qwen3-embedding:0.6b"

TOP_K = 3


client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = client.get_collection(
    name="pantrymate_recipes",
    embedding_function=None
)


def cosine_similarity(a, b):

    dot = sum(
        float(x) * float(y)
        for x, y in zip(a, b)
    )

    norm_a = math.sqrt(
        sum(float(x) ** 2 for x in a)
    )

    norm_b = math.sqrt(
        sum(float(y) ** 2 for y in b)
    )

    if norm_a == 0 or norm_b == 0:
        return 0

    return dot / (norm_a * norm_b)


def suggest_recipes(inventory):

    available = [
        item for item in inventory
        if item["quantity"] > 0
        and item["daysUntilExpiry"] >= 0
    ]

    if not available:
        return {"recipes": []}

    available.sort(
        key=lambda x: x["daysUntilExpiry"]
    )

    with open(DATA_FILE, encoding="utf-8") as f:

        recipes = json.load(f)

    if not recipes:
        return {"recipes": []}

    recipe_map = {
        recipe["id"]: recipe
        for recipe in recipes
    }

    query = ", ".join(
        dict.fromkeys(
            normalize_name(item["name"])
            for item in available
        )
    )

    print("Normalized query:", query)

    # Tạo embedding cho truy vấn
    response = ollama.embed(
        model=EMBEDDING_MODEL,
        input=(
            "Instruct: Retrieve recipes using "
            "the available ingredients.\n"
            f"Query: {query}"
        )
    )

    query_vector = response.embeddings[0]

    # Tái sử dụng embedding đã lưu trong ChromaDB
    vectors = collection.get(
        ids=list(recipe_map.keys()),
        include=["embeddings"]
    )

    ranked = []

    for recipe_id, vector in zip(
        vectors["ids"],
        vectors["embeddings"]
    ):

        recipe = recipe_map[recipe_id]

        semantic_score = max(
            0,
            min(
                1,
                cosine_similarity(
                    query_vector,
                    vector
                )
            )
        )

        ranked.append(
            rank_recipe(
                recipe,
                available,
                semantic_score
            )
        )

    ranked.sort(
        key=lambda item: item["scores"]["finalScore"],
        reverse=True
    )

    selected = select_diverse_recipes(
        ranked,
        limit=TOP_K
    )

    output = []

    for item in selected:

        recipe = item["recipe"]
        matching = item["matching"]

        output.append({
            "sourceRecipeId": recipe["id"],

            "name": recipe["nameVi"],

            "description": (
                f"Món ăn có "
                f"{matching['summary']['sufficientIngredients']}"
                f"/{matching['summary']['totalIngredients']} "
                f"nguyên liệu đủ số lượng."
            ),

            "ingredients": matching["ingredients"],

            "missingIngredients": matching[
                "missingIngredients"
            ],

            "needsReview": matching["needsReview"],

            "steps": recipe["stepsVi"],

            "scores": item["scores"],

            "sourceUrl": recipe["sourceUrl"],

            "sourceName": recipe["nameEn"],

            "license": recipe["license"]
        })

    return {
        "recipes": output
    }
