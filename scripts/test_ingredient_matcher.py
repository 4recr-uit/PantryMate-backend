import json
from pathlib import Path

from services.ingredient_matcher import match_recipe


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    BASE_DIR / "data/processed/recipes_normalized_vi.json"
)

with open(DATA_FILE, encoding="utf-8") as f:
    recipes = json.load(f)


inventory = [
    {
        "name": "Trứng",
        "quantity": 5,
        "unit": "quả",
        "daysUntilExpiry": 3
    },
    {
        "name": "Sữa",
        "quantity": 500,
        "unit": "ml",
        "daysUntilExpiry": 1
    },
    {
        "name": "Bột mì",
        "quantity": 300,
        "unit": "g",
        "daysUntilExpiry": 30
    }
]


for recipe in recipes:

    result = match_recipe(recipe, inventory)

    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=2
    ))

    print("=" * 50)
