import json
from pathlib import Path
from collections import Counter


BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data/processed"

PARSED_FILE = PROCESSED_DIR / "recipes_parsed_en.json"

VI_FILE = PROCESSED_DIR / "recipes_normalized_vi.json"

ALIASES_FILE = PROCESSED_DIR / "ingredient_aliases.json"

OUTPUT_FILE = PROCESSED_DIR / "recipes_catalog.json"

MIN_PARSE_RATE = 0.8


with open(PARSED_FILE, encoding="utf-8") as f:
    parsed_recipes = json.load(f)

with open(VI_FILE, encoding="utf-8") as f:
    vietnamese_recipes = json.load(f)

with open(ALIASES_FILE, encoding="utf-8") as f:
    aliases = json.load(f)


catalog = {}

stats = Counter()


def vietnamese_name(canonical):

    variants = aliases.get(canonical, [])

    for variant in variants:

        if any(
            ord(character) > 127
            for character in variant
        ):
            return variant

    return None


# ====================================
# CÔNG THỨC ĐÃ CHUẨN HÓA TIẾNG VIỆT
# ====================================

for recipe in vietnamese_recipes:

    recipe["language"] = "vi"

    recipe["parseRate"] = None

    recipe["processingType"] = "manual_normalization"

    catalog[recipe["id"]] = recipe

    stats["vietnamese"] += 1


# ====================================
# CÔNG THỨC TỰ ĐỘNG XỬ LÝ
# ====================================

for recipe in parsed_recipes:

    recipe_id = recipe["id"]

    # Không ghi đè công thức đã chuẩn hóa tiếng Việt
    if recipe_id in catalog:
        continue

    ingredients = recipe["ingredients"]

    if len(ingredients) < 3:

        stats["too_few_ingredients"] += 1
        continue

    parsed_count = sum(
        1
        for ingredient in ingredients
        if ingredient["parseStatus"] == "parsed"
    )

    parse_rate = parsed_count / len(ingredients)

    if parse_rate < MIN_PARSE_RATE:

        stats["low_parse_rate"] += 1
        continue

    normalized_ingredients = []

    for ingredient in ingredients:

        item = ingredient.copy()

        canonical = item["canonicalName"]

        item["nameVi"] = vietnamese_name(
            canonical
        )

        item["nameEn"] = canonical

        # Dữ liệu tự động vẫn cần kiểm tra
        item["requiresReview"] = True

        normalized_ingredients.append(item)

    output = {
        "id": recipe_id,

        "nameVi": None,

        "nameEn": recipe["nameEn"],

        "ingredients": normalized_ingredients,

        "stepsVi": None,

        "stepsEn": recipe["stepsEn"],

        "servings": recipe.get("servings"),

        "cookingTime": recipe.get("cookingTime"),

        "category": recipe.get("category"),

        "sourceUrl": recipe["sourceUrl"],

        "license": recipe["license"],

        "language": "en",

        "parseRate": round(parse_rate, 4),

        "processingType": "rule_based",

        "reviewed": False
    }

    catalog[recipe_id] = output

    stats["english"] += 1


# ====================================
# SAVE CATALOG
# ====================================

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

    json.dump(
        list(catalog.values()),
        f,
        ensure_ascii=False,
        indent=2
    )


print("========== RECIPE CATALOG ==========")

print("Total catalog:", len(catalog))

print("Vietnamese recipes:", stats["vietnamese"])

print("English recipes:", stats["english"])

print("Low parse rate:", stats["low_parse_rate"])

print("Too few ingredients:", stats["too_few_ingredients"])

print("Output:", OUTPUT_FILE)
