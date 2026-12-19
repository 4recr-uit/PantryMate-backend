import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data/raw/recipes_parsed.mini.json"
OUTPUT_FILE = BASE_DIR / "data/processed/recipes_cleaned.json"

with open(INPUT_FILE, encoding="utf-8") as f:
    raw_data = json.load(f)

cleaned_recipes = []
seen = set()
stats = Counter()

for record in raw_data:
    recipe = record.get("recipe_data") or {}
    info = recipe.get("infobox") or {}

    title = (recipe.get("title") or "").strip()
    source_url = recipe.get("url")

    ingredients = []
    steps = []
    notes = []

    for line in recipe.get("text_lines", []):

        section = (line.get("section") or "").strip().lower()
        text = (line.get("text") or "").strip()

        if not text:
            continue

        if "ingredient" in section:
            ingredients.append(text)

        elif (
            "procedure" in section
            or "instruction" in section
            or section in ["method", "directions", "preparation"]
        ):
            steps.append(text)

        elif any(
            word in section
            for word in ["note", "tip", "variation"]
        ):
            notes.append(text)

    if not title or not ingredients or not steps:
        stats["incomplete"] += 1
        continue

    key = source_url or title.casefold()

    if key in seen:
        stats["duplicate"] += 1
        continue

    seen.add(key)

    cleaned_recipes.append({
        "id": f"recipe_{len(cleaned_recipes) + 1:04d}",
        "name": title,
        "category": info.get("category"),
        "servings": info.get("servings"),
        "cookingTime": info.get("time"),
        "difficulty": info.get("difficulty"),
        "ingredients": ingredients,
        "steps": steps,
        "notes": notes,
        "sourceUrl": source_url,
        "license": "CC-BY-SA-4.0"
    })

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(
        cleaned_recipes,
        f,
        ensure_ascii=False,
        indent=2
    )

print("========== DATA CLEANING ==========")
print(f"Original records: {len(raw_data)}")
print(f"Valid recipes: {len(cleaned_recipes)}")
print(f"Incomplete recipes: {stats['incomplete']}")
print(f"Duplicate recipes: {stats['duplicate']}")
print(f"Output: {OUTPUT_FILE}")
