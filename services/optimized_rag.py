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

# PantryMate flags inventory with 0-3 days left. Days 4-7 are a fallback.
ALERT_DAYS = 3
EXPIRY_WINDOW = 7


def in_alert_window(urgency):
    return urgency >= EXPIRY_WINDOW + 1 - ALERT_DAYS


def expiry_priority(item, expiry_days):
    # Prefer verified matches. Never count a possible substitution as an exact match.
    matches = [
        (ingredient["status"] in ("sufficient", "insufficient"),
         EXPIRY_WINDOW + 1 - expiry_days[ingredient["canonicalName"]])
        for ingredient in item["matching"]["ingredients"]
        if ingredient["canonicalName"] in expiry_days
        and ingredient["status"] in ("sufficient", "insufficient", "unknown_quantity", "incompatible_unit")
        and ingredient.get("reviewReason") != "possible_substitution"
    ]
    return max(matches, default=(False, 0),
               key=lambda match: (in_alert_window(match[1]), match[0], match[1]))


def good_pantry_fit(item):
    return (item["scores"]["ingredientScore"] >= 0.5
            and len(item["matching"]["missingIngredients"]) <= 2)


def select_suggestions(ranked, previous, limit):
    # Reserve one slot even if the best urgent dish misses the overall top K.
    urgent = [item for item in ranked if item["expiryPriority"][1] > 0]
    selected = []
    if urgent:
        def urgent_key(item):
            verified, urgency = item["expiryPriority"]
            scores = item["scores"]
            return (
                in_alert_window(urgency),
                item["recipe"]["id"] not in previous,
                good_pantry_fit(item),
                verified,
                scores["finalScore"] + 0.015 * urgency,
                -len(item["matching"]["missingIngredients"]),
                scores["ingredientScore"],
            )

        selected.append(max(urgent, key=urgent_key))

    # The reserved dish also seeds the diversity and duplicate checks.
    for repeat in (False, True):
        if len(selected) >= limit:
            break
        pool = [item for item in ranked if (item["recipe"]["id"] in previous) == repeat]
        selected.extend(select_diverse_recipes(pool, limit=limit - len(selected), seed=selected))
    return selected


def suggest_recipes(inventory, language="vi", excluded_ingredients=None, limit=TOP_K, previous_recipe_ids=None):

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

    previous = set(previous_recipe_ids or [])
    expiry_days = {}
    for item in available:
        if item["daysUntilExpiry"] <= EXPIRY_WINDOW:
            expiry_days.setdefault(normalize_name(item["name"]), item["daysUntilExpiry"])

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
    evaluated = set()

    while True:

        search_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=candidate_limit,
            include=["distances"]
        )

        for recipe_id, distance in zip(
            search_results["ids"][0],
            search_results["distances"][0]
        ):

            # Chỉ sử dụng công thức trong catalog
            if recipe_id not in recipe_map or recipe_id in evaluated:
                continue
            evaluated.add(recipe_id)

            recipe = recipe_map[recipe_id]
            steps = recipe.get("stepsVi") or recipe.get("stepsEn") or []
            if not any(isinstance(step, str) and step.strip() for step in steps):
                continue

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

            result["expiryPriority"] = expiry_priority(result, expiry_days)
            ranked.append(result)

        fresh = [item for item in ranked if item["recipe"]["id"] not in previous]
        # Keep searching if the nearest batch only appears in poor pantry matches.
        nearest = EXPIRY_WINDOW + 1 - min(expiry_days.values()) if expiry_days else 0
        if candidate_limit >= total_indexed or (
            len(fresh) >= limit and (not nearest or any(
                item["expiryPriority"] == (True, nearest)
                and good_pantry_fit(item)
                for item in fresh
            ))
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

    selected = select_suggestions(ranked, previous, limit)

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
