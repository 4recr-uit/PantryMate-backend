import json
from pathlib import Path

import chromadb
import ollama

from services.ingredient_matcher import normalize_name
from services.recipe_ranker import (
    rank_recipe,
    select_diverse_recipes
)

from services.ingredient_exclusion import (
    build_exclusion_patterns,
    filter_inventory,
    recipe_contains_excluded
)


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    BASE_DIR / "data/processed/recipes_catalog.json"
)

DB_PATH = BASE_DIR / "data/chroma_db"

EMBEDDING_MODEL = "qwen3-embedding:0.6b"

TOP_K = 12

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

def uses_priority_ingredient(
    result,
    priority_names,
    allow_unverified=False
):

    valid_statuses = {
        "sufficient",
        "insufficient"
    }

    if allow_unverified:

        valid_statuses.update({
            "incompatible_unit",
            "unknown_quantity"
        })

    return any(
        ingredient["canonicalName"] in priority_names
        and ingredient["status"] in valid_statuses
        for ingredient in result["matching"]["ingredients"]
    )


def suggest_recipes(inventory, language="vi", excluded_ingredients=None, limit=TOP_K):

    if language not in ("vi", "en"):
        raise ValueError("Unsupported recipe language")

    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 20:
        raise ValueError("Recipe limit must be between 1 and 20")

    excluded_ingredients = excluded_ingredients or []
    exclusion_pattern = build_exclusion_patterns(
        excluded_ingredients
    )

    # =============================
    # 1. INVENTORY VALIDATION
    # =============================

    available = [
        item for item in inventory
        if item["quantity"] > 0
        and item["daysUntilExpiry"] >= 0
    ]

    available = filter_inventory(
        available,
        exclusion_pattern
    )

    if not available:
        return {"recipes": []}

    available.sort(
        key=lambda x: x["daysUntilExpiry"]
    )

    # ====================================
    # EXPIRY PRIORITY
    # ====================================

    urgent_inventory = [
        item for item in available
        if 0 <= item["daysUntilExpiry"] <= 7
    ]

    priority_names = set()

    if urgent_inventory:
        nearest_expiry = min(
            item["daysUntilExpiry"]
            for item in urgent_inventory
        )

        priority_names = {
            normalize_name(item["name"])
            for item in urgent_inventory
            if item["daysUntilExpiry"] == nearest_expiry
        }

    print(
        "Priority ingredients:",
        sorted(priority_names)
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

    if (language == "vi" or excluded_ingredients) and TRANSLATION_FILE.exists():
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

    # ====================================
    # FILTER EXCLUDED INGREDIENTS
    # ====================================

    original_count = len(recipes)

    recipes = [
        recipe for recipe in recipes
        if not recipe_contains_excluded(
            recipe,
            exclusion_pattern
        )
    ]

    # Cập nhật recipe_map sau khi loại công thức
    recipe_map = {
        recipe["id"]: recipe
        for recipe in recipes
    }

    print("Excluded ingredients:", excluded_ingredients)

    print(
        "Excluded recipes:",
        original_count - len(recipes)
    )

    print("Eligible catalog:", len(recipes))

    if not recipes:
        return {"recipes": []}

    # ===================================
    # APPLY REQUEST LANGUAGE
    # ===================================

    if language == "en":

        for recipe in recipes:

            recipe["language"] = "en"
            recipe["nameVi"] = None
            recipe["stepsVi"] = None

            for ingredient in recipe["ingredients"]:
                ingredient["nameVi"] = None

    print("Requested language:", language)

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

        # Tìm thêm ứng viên nếu chưa đủ số món yêu cầu
        has_priority_candidate = any(
        uses_priority_ingredient(item, priority_names)
            for item in ranked
        )

        if candidate_limit >= total_indexed:
            break

        if len(ranked) >= limit and (
            not priority_names
            or has_priority_candidate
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

    # Nếu đủ số món yêu cầu chứa nguyên liệu chính,
    # chỉ chọn trong nhóm đó.

    # ====================================
    # PRIORITY-AWARE RECIPE SELECTION
    # ====================================

    priority_candidates = [
        item for item in ranked
            if uses_priority_ingredient(item, priority_names)
        ]

    # Fallback khi khớp tên nguyên liệu ưu tiên
    # nhưng chưa xác nhận được định lượng.
    if not priority_candidates:
        priority_candidates = [
            item for item in ranked
            if uses_priority_ingredient(
                item,
                priority_names,
                allow_unverified=True
            )
    ]

    if priority_candidates:
        print(
            "Priority fallback: "
            "ingredient quantity requires confirmation"
        )

    priority_candidates.sort(
        key=lambda item: item["scores"]["finalScore"],
        reverse=True
        )

    print(
        "Priority recipe candidates:",
        len(priority_candidates)
        )

    selection_pool = (
        main_candidates
        if len(main_candidates) >= limit
        else ranked
        )

    if priority_candidates:

        best_priority = priority_candidates[0]

        selected = [best_priority]

        selected_ids = {
            best_priority["recipe"]["id"]
            }

        remaining = [
            item for item in selection_pool
            if item["recipe"]["id"] not in selected_ids
            ]

        if len(remaining) < limit - 1:

            remaining = [
                item for item in ranked
                if item["recipe"]["id"] not in selected_ids
                ]

        selected.extend(
            select_diverse_recipes(
                remaining,
                limit=limit - 1,
                seed=selected
                )
            )

    else:
        selected = select_diverse_recipes(
            selection_pool,
            limit=limit
            )

    print(
        "Selected recipes:",
        [
            item["recipe"]["nameEn"]
            for item in selected
            ]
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

        recipe_language = recipe.get("language", "en")

        sufficient = matching["summary"]["sufficientIngredients"]
        total = matching["summary"]["totalIngredients"]

        if recipe_language == "en":

            description = (
                f"You have sufficient quantities of "
                f"{sufficient}/{total} required ingredients."
            )

        else:

            description = (
                f"Món ăn có {sufficient}/{total} "
                f"nguyên liệu đủ số lượng."
            )

        # Công thức chưa được kiểm tra cần người dùng xác nhận
        reviewed = recipe.get("reviewed", False)

        output.append({
            "sourceRecipeId": recipe["id"],

            "name": recipe_name,

            "language": recipe_language,

            "description": description,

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
