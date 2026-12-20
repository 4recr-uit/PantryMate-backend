import json
import re

from pathlib import Path
from collections import defaultdict

from services.unit_converter import normalize_quantity


BASE_DIR = Path(__file__).resolve().parent.parent

ALIASES_FILE = (
    BASE_DIR / "data/processed/ingredient_aliases.json"
)


with open(ALIASES_FILE, encoding="utf-8") as f:
    aliases = json.load(f)


# =========================================
# 1. INGREDIENT ALIASES
# =========================================

EXTRA_ALIASES = {
    "eggs": [
        "egg", "eggs",
        "trứng", "trứng gà"
    ],

    "milk": [
        "milk", "sữa", "sữa tươi"
    ],

    "garlic": [
        "garlic",
        "garlic clove",
        "garlic cloves",
        "1 garlic clove",
        "tỏi", "tép tỏi", "củ tỏi"
    ],

    "onion": [
        "onion", "onions",
        "hành tây"
    ],

    "tomato": [
        "tomato", "tomatoes",
        "cà chua"
    ],

    "potato": [
        "potato", "potatoes",
        "khoai tây"
    ],

    "carrot": [
        "carrot", "carrots",
        "cà rốt"
    ],

    "chicken": [
        "chicken", "thịt gà", "gà"
    ],

    "pork": [
        "pork", "thịt heo", "thịt lợn"
    ],

    "beef": [
        "beef", "thịt bò"
    ],

    "rice": [
        "rice", "raw rice",
        "gạo", "gạo sống"
    ],

    "cooked rice": [
        "cooked rice",
        "cơm", "cơm chín",
        "gạo đã nấu chín"
    ],

    "wheat flour": [
        "flour",
        "wheat flour",
        "plain flour",
        "all-purpose flour",
        "all purpose flour",
        "bột mì",
        "bột mì đa dụng"
    ],

    "sugar": [
        "sugar", "đường"
    ],

    "salt": [
        "salt", "muối"
    ],

    "baking powder": [
        "baking powder", "bột nở"
    ],

    "baking soda": [
        "baking soda", "muối nở"
    ],

    "vegetable oil": [
        "vegetable oil",
        "dầu thực vật", "dầu ăn"
    ],

    "canola oil": [
        "canola oil", "dầu cải"
    ],

    "water": [
        "water", "nước"
    ],

    "soy sauce": [
        "soy sauce",
        "nước tương", "xì dầu"
    ],

    "fish sauce": [
        "fish sauce", "nước mắm"
    ],

    "vinegar": [
        "vinegar", "giấm", "dấm"
    ],

    "mushroom": [
        "mushroom", "mushrooms", "nấm"
    ],

    "bell pepper": [
        "bell pepper",
        "bell peppers",
        "ớt chuông"
    ],

    "black pepper": [
        "black pepper", "tiêu đen"
    ]
}


def clean_name(name):

    return re.sub(
        r"\s+",
        " ",
        name.strip().casefold()
    )


# Xây dựng bảng tra cứu một lần khi import.
ALIAS_LOOKUP = {}


for canonical, variants in aliases.items():

    for variant in variants:

        ALIAS_LOOKUP[
            clean_name(variant)
        ] = clean_name(canonical)


# Ưu tiên tên canonical của từ điển gốc.
for canonical in aliases:

    ALIAS_LOOKUP[
        clean_name(canonical)
    ] = clean_name(canonical)


# Bổ sung alias đã xác định.
for canonical, variants in EXTRA_ALIASES.items():

    canonical = clean_name(canonical)

    ALIAS_LOOKUP[canonical] = canonical

    for variant in variants:

        ALIAS_LOOKUP[
            clean_name(variant)
        ] = canonical


def normalize_name(name):

    name = clean_name(name)

    return ALIAS_LOOKUP.get(
        name,
        name
    )


# =========================================
# 2. RELATED INGREDIENTS
# =========================================

# Các nguyên liệu có liên quan nhưng không được
# tự động coi là thay thế hoàn toàn cho nhau.

RELATED_INGREDIENTS = {
    "chicken": {
        "boneless chicken",
        "chicken breast",
        "chicken thigh",
        "chicken thighs",
        "chicken wings"
    },

    "pork": {
        "ground pork",
        "pork loin",
        "pork chops",
        "pork loin or pork chops",
        "pork belly"
    },

    "beef": {
        "ground beef",
        "beef steak",
        "beef steak strips"
    }
}


def find_related_items(name, grouped_inventory):

    related = set()

    # Xử lý những lựa chọn được ghi rõ,
    # ví dụ chicken or fish.
    if " or " in name:

        alternatives = [
            normalize_name(value)
            for value in name.split(" or ")
        ]

        related.update(alternatives)

    # Kiểm tra các nhóm nguyên liệu có liên quan.
    for canonical, variants in RELATED_INGREDIENTS.items():

        family = {
            normalize_name(canonical),
            *[
                normalize_name(variant)
                for variant in variants
            ]
        }

        if name in family:

            related.update(family)

    related.discard(name)

    return sorted(
        related & set(grouped_inventory)
    )


# =========================================
# 3. BUILD INVENTORY
# =========================================

def build_inventory(inventory):

    grouped = defaultdict(list)

    for item in inventory:

        if item["daysUntilExpiry"] < 0:
            continue

        if item["quantity"] <= 0:
            continue

        name = normalize_name(item["name"])

        grouped[name].append(item)

    # Ưu tiên sử dụng lô có hạn sử dụng gần nhất.
    for items in grouped.values():

        items.sort(
            key=lambda item: item["daysUntilExpiry"]
        )

    return dict(grouped)


# =========================================
# 4. INVENTORY BALANCES
# =========================================

def build_balances(grouped_inventory):

    balances = {}

    for name, items in grouped_inventory.items():

        for index, item in enumerate(items):

            converted = normalize_quantity(
                item["quantity"],
                item["unit"]
            )

            balances[(name, index)] = (
                converted.copy()
                if converted is not None
                else None
            )

    return balances


# =========================================
# 5. MATCH ONE INGREDIENT
# =========================================

def match_ingredient(
    required,
    grouped_inventory,
    balances=None
):

    name = normalize_name(
        required["nameEn"]
    )

    if balances is None:

        balances = build_balances(
            grouped_inventory
        )

    matching_items = grouped_inventory.get(
        name,
        []
    )

    required_normalized = normalize_quantity(
        required["quantity"],
        required["unit"]
    )

    result = {
        "name": (
            required.get("nameVi")
            or required["nameEn"]
        ),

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

        result["unit"] = (
            required_normalized["unit"]
        )

    # -------------------------------------
    # Không khớp chính xác
    # -------------------------------------

    if not matching_items:

        related = find_related_items(
            name,
            grouped_inventory
        )

        if related:

            # Giữ status tương thích với Android.
            # Không tự động tính là đủ nguyên liệu.

            result["status"] = "unknown_quantity"

            result["reviewReason"] = (
                "possible_substitution"
            )

            result["candidateInventoryNames"] = (
                related
            )

            return result

        result["status"] = "missing"

        result["availableQuantity"] = 0

        result["missingQuantity"] = (
            result["requiredQuantity"]
        )

        return result

    # -------------------------------------
    # Không xác định được lượng cần dùng
    # -------------------------------------

    if required_normalized is None:

        result["status"] = "unknown_quantity"

        return result

    # -------------------------------------
    # Cộng số lượng còn khả dụng
    # -------------------------------------

    total_available = 0

    compatible_items = []
    incompatible_items = 0

    for index, item in enumerate(matching_items):

        balance = balances.get(
            (name, index)
        )

        if balance is None:

            incompatible_items += 1
            continue

        if (
            balance["dimension"]
            != required_normalized["dimension"]
        ):

            incompatible_items += 1
            continue

        compatible_items.append(
            (name, index)
        )

        total_available += balance["quantity"]

    if not compatible_items:

        result["status"] = "incompatible_unit"

        return result

    required_quantity = (
        required_normalized["quantity"]
    )

    result["availableQuantity"] = round(
        total_available,
        4
    )

    missing = max(
        0,
        required_quantity - total_available
    )

    # -------------------------------------
    # Phân bổ tồn kho dùng cho dòng nguyên liệu
    # -------------------------------------

    remaining_required = required_quantity

    for key in compatible_items:

        if remaining_required <= 0:
            break

        balance = balances[key]

        used = min(
            remaining_required,
            balance["quantity"]
        )

        balance["quantity"] -= used

        remaining_required -= used

    # -------------------------------------
    # Xác định trạng thái
    # -------------------------------------

    if missing <= 1e-9:

        result["status"] = "sufficient"

        result["missingQuantity"] = 0

    elif incompatible_items > 0:

        result["status"] = "unknown_quantity"

    else:

        result["status"] = "insufficient"

        result["missingQuantity"] = round(
            missing,
            4
        )

    return result


# =========================================
# 6. MATCH ENTIRE RECIPE
# =========================================

def match_recipe(recipe, inventory):

    grouped_inventory = build_inventory(
        inventory
    )

    # Mỗi công thức có một bản số dư riêng,
    # không thay đổi inventory thật.

    balances = build_balances(
        grouped_inventory
    )

    matched = []

    for ingredient in recipe["ingredients"]:

        result = match_ingredient(
            ingredient,
            grouped_inventory,
            balances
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
        1
        for ingredient in matched
        if ingredient["status"] == "sufficient"
    )

    total = len(matched)

    return {
        "recipeId": recipe["id"],

        "recipeName": (
            recipe.get("nameVi")
            or recipe["nameEn"]
        ),

        "ingredients": matched,

        "missingIngredients": missing_ingredients,

        "needsReview": needs_review,

        "summary": {
            "totalIngredients": total,

            "sufficientIngredients": sufficient_count,

            "missingIngredients": len(
                missing_ingredients
            ),

            "needsReview": len(needs_review),

            "quantityCoverage": (
                sufficient_count / total
                if total else 0
            )
        }
    }
