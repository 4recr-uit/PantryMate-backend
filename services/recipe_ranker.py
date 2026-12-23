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
                EXPIRY_THRESHOLD + 1 - item["daysUntilExpiry"]
            ) / (EXPIRY_THRESHOLD + 1)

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


def get_protein_families(name):

    name = normalize_name(name)

    excluded = [
        "broth",
        "stock",
        "bouillon",
        "sauce",
        "seasoning",
        "flavor",
        "flavour",
        "fat",
        "powder",
        "paste"
    ]

    # Nước dùng, gia vị và sốt không được
    # tính như nguyên liệu thịt chính.
    if any(
        re.search(
            rf"\b{re.escape(word)}\b",
            name
        )
        for word in excluded
    ):
        return set()

    families = set()

    for family, variants in PROTEIN_FAMILIES.items():

        for variant in variants:

            if re.search(
                rf"(?<!\w){re.escape(variant)}(?!\w)",
                name
            ):
                families.add(family)
                break

    return families


def calculate_main_ingredient_score(recipe, inventory):

    inventory_families = set()
    inventory_protein_names = set()

    for item in inventory:

        if (
            item["quantity"] <= 0
            or item["daysUntilExpiry"] < 0
        ):
            continue

        name = normalize_name(item["name"])

        families = get_protein_families(name)

        if families:

            inventory_families.update(families)
            inventory_protein_names.add(name)

    # Không có thịt, cá hoặc tôm trong kho.
    if not inventory_families:
        return None

    recipe_families = set()
    recipe_protein_names = set()

    for ingredient in recipe["ingredients"]:

        name = normalize_name(
            ingredient["nameEn"]
        )

        families = get_protein_families(name)

        if families:

            recipe_families.update(families)
            recipe_protein_names.add(name)

    # Khớp trực tiếp tên nguyên liệu.
    exact_matches = (
        inventory_protein_names
        & recipe_protein_names
    )

    if exact_matches:
        return 1.0

    # Khớp nhóm nguyên liệu nhưng không
    # nhất thiết thay thế được hoàn toàn.
    family_matches = (
        inventory_families
        & recipe_families
    )

    if family_matches:
        return 0.6

    return 0.0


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

    missing_count = len(
        matching["missingIngredients"]
    )

    total_ingredients = max(
        1,
        len(recipe["ingredients"])
    )

    missing_ratio = (
        missing_count / total_ingredients
    )

    review_count = len(
        matching.get("needsReview", [])
    )

    missing_penalty = min(
        0.30,
        0.10 * missing_ratio + 0.025 * missing_count + 0.01 * review_count
    )

    # Reward urgent batches in proportion to how much of the recipe is usable.
    pantry_fit = (ingredient_score + quantity_score) / 2
    expiry_bonus = 0.15 * expiry_score * pantry_fit / (1 + 0.25 * missing_count)
    final_score = max(
        0,
        0.20 * query_score
        + 0.15 * main_score
        + 0.25 * ingredient_score
        + 0.20 * quantity_score
        + 0.05 * semantic_score
        + expiry_bonus
        - missing_penalty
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


def select_diverse_recipes(ranked, limit=3, seed=None):

    remaining = list(ranked)
    selected = []
    seed = seed or []
    used_categories = {
        item["recipe"].get("category") for item in seed
        if item["recipe"].get("category")
    }
    used_ingredients = {
        name for item in seed for name in item.get("matchedInventoryNames", [])
    }
    seen_ids = {item["recipe"]["id"] for item in seed}
    remaining = [item for item in remaining if item["recipe"]["id"] not in seen_ids]

    while remaining and len(selected) < limit:

        def adjusted_score(item):

            score = item["scores"]["finalScore"]

            category = item["recipe"].get("category")

            # Giảm ưu tiên món cùng nhóm
            if category and category in used_categories:
                score -= 0.12

            matched = set(item.get("matchedInventoryNames", []))
            if matched:
                score -= 0.08 * len(matched & used_ingredients) / len(matched)

            return score, item.get("expiryPriority", (False, 0))

        best = max(
            remaining,
            key=adjusted_score
        )

        selected.append(best)
        remaining = [
            item for item in remaining
            if item["recipe"]["id"] != best["recipe"]["id"]
        ]
        used_ingredients.update(best.get("matchedInventoryNames", []))

        category = best["recipe"].get("category")

        if category:
            used_categories.add(category)

    return selected
