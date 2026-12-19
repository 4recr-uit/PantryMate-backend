import json
from pathlib import Path

from services.unit_converter import normalize_quantity


BASE_DIR = Path(__file__).resolve().parent.parent

ALIASES_FILE = (
    BASE_DIR / "data/processed/ingredient_aliases.json"
)

with open(ALIASES_FILE, encoding="utf-8") as f:
    aliases = json.load(f)


# Bổ sung các nguyên liệu thường gặp
aliases.update({
    "baking powder": ["bột nở", "baking powder"],
    "vegetable oil": ["dầu thực vật", "dầu ăn", "vegetable oil"],
    "canola oil": ["dầu cải", "canola oil"],
    "water": ["nước", "water"]
})


def normalize_name(name):

    name = name.strip().casefold()

    for canonical, variants in aliases.items():

        normalized_variants = [
            variant.casefold()
            for variant in variants
        ]

        if name == canonical.casefold():
            return canonical

        if name in normalized_variants:
            return canonical

    return name


# ===================================
# BUILD INVENTORY
# ===================================

def build_inventory(inventory):

    grouped = {}

    for item in inventory:

        # Loại bỏ nguyên liệu đã hết hạn
        if item["daysUntilExpiry"] < 0:
            continue

        if item["quantity"] <= 0:
            continue

        name = normalize_name(item["name"])

        grouped.setdefault(name, []).append(item)

    return grouped


# ===================================
# MATCH ONE INGREDIENT
# ===================================

def match_ingredient(required, grouped_inventory):

    name = normalize_name(required["nameEn"])

    matching_items = grouped_inventory.get(name, [])

    required_normalized = normalize_quantity(
        required["quantity"],
        required["unit"]
    )

    result = {
        "name": required.get("nameVi") or required["nameEn"],
        "canonicalName": name,
        "status": None,
        "requiredQuantity": required["quantity"],
        "availableQuantity": None,
        "missingQuantity": None,
        "unit": required["unit"]
    }

    if required_normalized is not None:

        result["requiredQuantity"] = (
            required_normalized["quantity"]
        )

        result["unit"] = required_normalized["unit"]

    # Không có nguyên liệu trong kho
    if not matching_items:

        result["status"] = "missing"
        result["availableQuantity"] = 0

        result["missingQuantity"] = (
            result["requiredQuantity"]
        )

        return result

    # Không xác định được lượng cần dùng
    if required_normalized is None:

        result["status"] = "unknown_quantity"

        return result

    total_available = 0
    compatible_items = 0
    incompatible_items = 0

    # Cộng số lượng từ nhiều bản ghi cùng nguyên liệu
    for item in matching_items:

        converted = normalize_quantity(
            item["quantity"],
            item["unit"]
        )

        if converted is None:

            incompatible_items += 1
            continue

        if (
            converted["dimension"]
            != required_normalized["dimension"]
        ):

            incompatible_items += 1
            continue

        total_available += converted["quantity"]
        compatible_items += 1

    # Không thể quy đổi đơn vị
    if compatible_items == 0:

        result["status"] = "incompatible_unit"

        return result

    required_quantity = (
        required_normalized["quantity"]
    )

    result["availableQuantity"] = round(
        total_available, 4
    )

    missing = max(
        0,
        required_quantity - total_available
    )

    if missing == 0:

        result["status"] = "sufficient"
        result["missingQuantity"] = 0

    elif incompatible_items > 0:

        # Có thêm nguyên liệu nhưng chưa quy đổi được
        result["status"] = "unknown_quantity"

    else:

        result["status"] = "insufficient"
        result["missingQuantity"] = round(missing, 4)

    return result


# ===================================
# MATCH ENTIRE RECIPE
# ===================================

def match_recipe(recipe, inventory):

    grouped_inventory = build_inventory(inventory)

    matched = []

    for ingredient in recipe["ingredients"]:

        result = match_ingredient(
            ingredient,
            grouped_inventory
        )

        matched.append(result)

    missing_ingredients = [
        ingredient
        for ingredient in matched
        if ingredient["status"] in [
            "missing",
            "insufficient"
        ]
    ]

    needs_review = [
        ingredient
        for ingredient in matched
        if ingredient["status"] in [
            "unknown_quantity",
            "incompatible_unit"
        ]
    ]

    sufficient_count = sum(
        1 for ingredient in matched
        if ingredient["status"] == "sufficient"
    )

    total = len(matched)

    return {
        "recipeId": recipe["id"],
        "recipeName": recipe.get("nameVi") or recipe["nameEn"],
        "ingredients": matched,
        "missingIngredients": missing_ingredients,
        "needsReview": needs_review,
        "summary": {
            "totalIngredients": total,
            "sufficientIngredients": sufficient_count,
            "missingIngredients": len(missing_ingredients),
            "needsReview": len(needs_review),
            "quantityCoverage": (
                sufficient_count / total if total else 0
            )
        }
    }
