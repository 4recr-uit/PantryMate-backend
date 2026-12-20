import json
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
    BASE_DIR / "data/processed/recipes_catalog.json"
)

DB_PATH = BASE_DIR / "data/chroma_db"

EMBEDDING_MODEL = "qwen3-embedding:0.6b"

TOP_K = 3

CANDIDATE_LIMIT = 500

TRANSLATION_FILE = (
    BASE_DIR
    / "data/processed/recipe_translations_vi.json"
)


client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = client.get_collection(
    name="pantrymate_recipes",
    embedding_function=None
)


def suggest_recipes(inventory):

    # =============================
    # 1. INVENTORY VALIDATION
    # =============================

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

    # =============================
    # 2. LOAD RECIPE CATALOG
    # =============================

    with open(DATA_FILE, encoding="utf-8") as f:

        recipes = json.load(f)

    recipe_map = {
        recipe["id"]: recipe
        for recipe in recipes
    }

    print("Catalog size:", len(recipe_map))

    translations = {}

    if TRANSLATION_FILE.exists():
        with open(TRANSLATION_FILE, encoding="utf-8") as f:
            translations = json.load(f)

    translated_count = 0

    for recipe in recipes:

        translated = translations.get(recipe["id"])

        if not translated:
            continue

        # Kiểm tra cấu trúc bản dịch
        if (
            len(translated["ingredientsVi"])
            != len(recipe["ingredients"])
            or len(translated["stepsVi"])
            != len(recipe.get("stepsEn", []))
        ):
            continue

        recipe["nameVi"] = translated["nameVi"]
        recipe["stepsVi"] = translated["stepsVi"]
        recipe["language"] = "vi"

        for ingredient, translated_name in zip(
            recipe["ingredients"],
            translated["ingredientsVi"]
        ):
            if not ingredient.get("nameVi"):
                ingredient["nameVi"] = translated_name

        translated_count += 1

    print(
        "Cached translations applied:",
        translated_count
    )

    print(
        "Vietnamese recipes:",
        sum(
            recipe.get("language") == "vi"
            for recipe in recipes
        )
    )

    # =============================
    # 3. NORMALIZE QUERY
    # =============================

    query = ", ".join(
        dict.fromkeys(
            normalize_name(item["name"])
            for item in available
        )
    )

    print("Normalized query:", query)

    # =============================
    # 4. QUERY EMBEDDING
    # =============================

    response = ollama.embed(
        model=EMBEDDING_MODEL,
        input=(
            "Instruct: Retrieve recipes using "
            "the available ingredients.\n"
            f"Query: {query}"
        )
    )

    query_embedding = response.embeddings[0]

    # =============================
    # 5. VECTOR SEARCH
    # =============================

    total_indexed = collection.count()

    if total_indexed == 0:
        return {"recipes": []}

    candidate_limit = min(
        CANDIDATE_LIMIT,
        total_indexed
    )

    ranked = []

    while True:

        search_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=candidate_limit,
            include=["distances"]
        )

        ranked = []

        for recipe_id, distance in zip(
            search_results["ids"][0],
            search_results["distances"][0]
        ):

            # Chỉ sử dụng công thức trong catalog
            if recipe_id not in recipe_map:
                continue

            recipe = recipe_map[recipe_id]

            semantic_score = max(
                0,
                min(1, 1 - distance)
            )

            result = rank_recipe(
                recipe,
                available,
                semantic_score
            )

            # Loại công thức không khớp nguyên liệu nào
            if (
                    result["scores"]["ingredientScore"] <= 0
                    and result["scores"]["mainIngredientScore"] <= 0
                    ):
                continue

            ranked.append(result)

        # Tìm thêm ứng viên nếu chưa đủ 3 món
        if (
            len(ranked) >= TOP_K
            or candidate_limit >= total_indexed
        ):
            break

        candidate_limit = min(
            candidate_limit * 3,
            total_indexed
        )

    print("Vector candidates:", candidate_limit)
    print("Eligible candidates:", len(ranked))

    # =============================
    # 6. HYBRID RANKING
    # =============================

    ranked.sort(
        key=lambda item: item["scores"]["finalScore"],
        reverse=True
    )

    main_candidates = [
            item for item in ranked
            if item["hasMainIngredient"]
            and item["scores"]["mainIngredientScore"] > 0
            ]

    # Nếu đủ 3 món chứa nguyên liệu chính,
    # chỉ chọn trong nhóm đó.
    if len(main_candidates) >= TOP_K:
        selected = select_diverse_recipes(
            main_candidates,
            limit=TOP_K
        )
    else:
        selected = select_diverse_recipes(
            ranked,
            limit=TOP_K
        )

    # =============================
    # 7. BUILD RESPONSE
    # =============================

    output = []

    for item in selected:

        recipe = item["recipe"]

        matching = item["matching"]

        recipe_name = (
            recipe.get("nameVi")
            or recipe["nameEn"]
        )

        steps = (
            recipe.get("stepsVi")
            or recipe.get("stepsEn")
            or []
        )

        # Công thức chưa được kiểm tra cần người dùng xác nhận
        reviewed = recipe.get("reviewed", False)

        output.append({
            "sourceRecipeId": recipe["id"],

            "name": recipe_name,

            "language": recipe.get(
                "language",
                "en"
            ),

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

            "requiresConfirmation": not reviewed,

            "steps": steps,

            "scores": item["scores"],

            "sourceUrl": recipe["sourceUrl"],

            "sourceName": recipe["nameEn"],

            "matchedInventoryNames": item["matchedInventoryNames"],

            "license": recipe["license"]
        })

    return {
        "recipes": output
    }
