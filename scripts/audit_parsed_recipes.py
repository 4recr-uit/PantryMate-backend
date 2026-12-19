import json
import random
import re
from pathlib import Path
from collections import Counter


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    BASE_DIR / "data/processed/recipes_parsed_en.json"
)


with open(DATA_FILE, encoding="utf-8") as f:
    recipes = json.load(f)


unknown = []

recipe_stats = Counter()

for recipe in recipes:

    ingredients = recipe["ingredients"]

    parsed = sum(
        1 for item in ingredients
        if item["parseStatus"] == "parsed"
    )

    total = len(ingredients)

    if not total:
        continue

    rate = parsed / total

    if rate == 1:
        recipe_stats["100%"] += 1

    elif rate >= 0.8:
        recipe_stats["80-99%"] += 1

    elif rate >= 0.5:
        recipe_stats["50-79%"] += 1

    else:
        recipe_stats["below 50%"] += 1

    for ingredient in ingredients:

        if ingredient["parseStatus"] == "unknown":

            unknown.append(
                ingredient["sourceText"]
            )


print("========== RECIPE COVERAGE ==========")

for key, value in recipe_stats.items():

    print(f"{key}: {value} recipes")


print("\n========== COMMON UNKNOWN LINES ==========")

for text, count in Counter(unknown).most_common(25):

    print(f"{count:4d} | {text}")


print("\n========== RANDOM UNKNOWN SAMPLES ==========")

random.seed(42)

for text in random.sample(
    unknown,
    min(40, len(unknown))
):

    print("-", text)


print("\n========== UNKNOWN TYPES ==========")

types = Counter()

for text in unknown:

    text = text.strip()

    if re.match(r"^\d", text):

        types["Starts with number"] += 1

    elif re.match(r"^[½¼¾⅓⅔⅛⅜⅝⅞]", text):

        types["Starts with fraction"] += 1

    else:

        types["No clear numeric prefix"] += 1


for key, value in types.items():

    print(f"{key}: {value}")
