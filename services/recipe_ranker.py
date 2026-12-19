import re
from services.ingredient_matcher import (
    normalize_name,
    build_inventory,
    match_recipe
)

from services.unit_converter import normalize_quantity


EXPIRY_THRESHOLD = 7


def calculate_expiry_score(recipe, inventory):

    grouped = build_inventory(inventory)

    total_weight = 0
    used_weight = 0

    for name, items in grouped.items():

        urgent_items = [
            item for item in items
            if item["daysUntilExpiry"] <= EXPIRY_THRESHOLD
        ]

        if not urgent_items:
            continue

        required_items = [
            ingredient
            for ingredient in recipe["ingredients"]
            if normalize_name(ingredient["nameEn"]) == name
        ]

        # Ưu tiên sử dụng lô nguyên liệu hết hạn trước
        urgent_items.sort(
            key=lambda x: x["daysUntilExpiry"]
        )

        requirements = {}

        for ingredient in required_items:

            converted = normalize_quantity(
                ingredient["quantity"],
                ingredient["unit"]
            )

            if converted is not None:

                dimension = converted["dimension"]

                requirements[dimension] = (
                    requirements.get(dimension, 0)
                    + converted["quantity"]
                )

        for item in urgent_items:

            urgency = (
                EXPIRY_THRESHOLD - item["daysUntilExpiry"]
            ) / EXPIRY_THRESHOLD

            total_weight += urgency

            available = normalize_quantity(
                item["quantity"],
                item["unit"]
            )

            if available is None:
                continue

            dimension = available["dimension"]

            needed = requirements.get(dimension, 0)

            used = min(
                needed,
                available["quantity"]
            )

            requirements[dimension] = max(
                0,
                needed - used
            )

            if available["quantity"] > 0:

                used_ratio = (
                    used / available["quantity"]
                )

                used_weight += urgency * used_ratio

    if total_weight == 0:
        return 0

    return used_weight / total_weight

PROTEIN_FAMILIES = {
    "chicken": [
        "chicken",
        "chicken breast",
        "chicken thigh"
    ],

    "pork": [
        "pork",
        "ground pork"
    ],

    "beef": [
        "beef",
        "ground beef"
    ],

    "fish": [
        "fish",
        "salmon",
        "tuna",
        "tilapia",
        "cod"
    ],

    "shrimp": [
        "shrimp",
        "prawn",
        "prawns"
    ]
}


def get_protein_family(name):

    name = normalize_name(name)

    # Không xem nước dùng và gia vị là thịt
    excluded = [
        "broth",
        "stock",
        "bouillon",
        "sauce",
        "seasoning",
        "flavor"
    ]

    if any(word in name for word in excluded):
        return None

    for family, variants in PROTEIN_FAMILIES.items():

        for variant in variants:

            if re.search(
                rf"(?<!\w){re.escape(variant)}(?!\w)",
                name
            ):
                return family

    return None


def calculate_main_ingredient_score(recipe, inventory):

    inventory_families = {
        get_protein_family(item["name"])
        for item in inventory
        if item["quantity"] > 0
        and item["daysUntilExpiry"] >= 0
    }

    inventory_families.discard(None)

    recipe_families = {
        get_protein_family(ingredient["nameEn"])
        for ingredient in recipe["ingredients"]
    }

    recipe_families.discard(None)

    if not inventory_families:
        return None

    matched = (
        inventory_families & recipe_families
    )

    return len(matched) / len(inventory_families)


def rank_recipe(recipe, inventory, semantic_score):

    matching = match_recipe(recipe, inventory)

    grouped = build_inventory(inventory)

    inventory_names = set(grouped.keys())

    recipe_names = {
        normalize_name(ingredient["nameEn"])
        for ingredient in recipe["ingredients"]
    }

    matched_names = (
        inventory_names & recipe_names
    )

    query_score = (
        len(matched_names) / len(inventory_names)
        if inventory_names else 0
    )

    ingredient_score = (
        len(matched_names) / len(recipe_names)
        if recipe_names else 0
    )

    quantity_score = (
        matching["summary"]["quantityCoverage"]
    )

    expiry_score = calculate_expiry_score(
        recipe,
        inventory
    )

    main_score = calculate_main_ingredient_score(
        recipe,
        inventory
    )

    has_main_ingredient = main_score is not None

    if main_score is None:
        main_score = query_score

    final_score = (
        0.35 * query_score
        + 0.20 * main_score
        + 0.15 * ingredient_score
        + 0.15 * expiry_score
        + 0.10 * quantity_score
        + 0.05 * semantic_score
    )

    missing_count = len(
        matching["missingIngredients"]
    )

    missing_penalty = min(
        0.25,
        missing_count * 0.015
    )

    final_score = max(
        0,
        final_score - missing_penalty
    )

    return {
        "recipe": recipe,

        "matching": matching,

        "matchedInventoryNames": sorted(
            matched_names
        ),

        "hasMainIngredient": has_main_ingredient,

        "scores": {
            "semanticScore": round(semantic_score, 4),
            "ingredientScore": round(ingredient_score, 4),
            "queryScore": round(query_score, 4),
            "mainIngredientScore": round(main_score, 4),
            "expiryScore": round(expiry_score, 4),
            "quantityScore": round(quantity_score, 4),
            "finalScore": round(final_score, 4),
            "missingPenalty": round(missing_penalty, 4),
        }
    }


def select_diverse_recipes(ranked, limit=3):

    remaining = list(ranked)
    selected = []
    used_categories = set()

    while remaining and len(selected) < limit:

        def adjusted_score(item):

            score = item["scores"]["finalScore"]

            category = item["recipe"].get("category")

            # Giảm ưu tiên món cùng nhóm
            if category and category in used_categories:
                score -= 0.12

            return score

        best = max(
            remaining,
            key=adjusted_score
        )

        selected.append(best)
        remaining.remove(best)

        category = best["recipe"].get("category")

        if category:
            used_categories.add(category)

    return selected
