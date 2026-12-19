import json
import time
from pathlib import Path
from collections import Counter

from services.ingredient_parser import parse_ingredient
from services.ingredient_matcher import normalize_name


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data/processed/recipes_cleaned.json"
)

OUTPUT_FILE = (
    BASE_DIR / "data/processed/recipes_parsed_en.json"
)


with open(INPUT_FILE, encoding="utf-8") as f:
    recipes = json.load(f)


processed = []
stats = Counter()

start = time.monotonic()


for recipe in recipes:

    ingredients = []

    for index, raw in enumerate(recipe["ingredients"]):

        ingredient = parse_ingredient(raw)

        ingredient["sourceIndex"] = index

        ingredient["canonicalName"] = normalize_name(
            ingredient["nameEn"]
        )

        ingredients.append(ingredient)

        stats["total_ingredients"] += 1

        stats[ingredient["parseStatus"]] += 1

    output = {
        "id": recipe["id"],
        "nameEn": recipe["name"],
        "servings": recipe.get("servings"),
        "cookingTime": recipe.get("cookingTime"),
        "category": recipe.get("category"),
        "ingredients": ingredients,
        "stepsEn": recipe["steps"],
        "sourceUrl": recipe["sourceUrl"],
        "license": recipe["license"],
        "reviewed": False
    }

    processed.append(output)


with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

    json.dump(
        processed,
        f,
        ensure_ascii=False,
        indent=2
    )


print("========== DATA PREPROCESSING ==========")

print("Recipes:", len(processed))

print(
    "Total ingredients:",
    stats["total_ingredients"]
)

print("Parsed ingredients:", stats["parsed"])

print("Unknown ingredients:", stats["unknown"])

if stats["total_ingredients"]:

    rate = (
        stats["parsed"]
        / stats["total_ingredients"]
        * 100
    )

    print(f"Parse rate: {rate:.2f}%")

print(
    f"Processing time: "
    f"{time.monotonic() - start:.2f}s"
)

print("Output:", OUTPUT_FILE)
