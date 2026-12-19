import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = BASE_DIR / "data/processed/recipes_cleaned.json"

OUTPUT_FILE = (
    BASE_DIR / "data/processed/recipes_normalized_vi.json"
)

with open(RAW_FILE, encoding="utf-8") as f:
    raw_recipes = {
        recipe["id"]: recipe
        for recipe in json.load(f)
    }

with open(OUTPUT_FILE, encoding="utf-8") as f:
    normalized_recipes = {
        recipe["id"]: recipe
        for recipe in json.load(f)
    }


def fix_recipe(recipe_id, name_vi, ingredients, steps=None):

    source = raw_recipes[recipe_id]

    if len(ingredients) != len(source["ingredients"]):
        raise ValueError(
            f"Ingredient count mismatch: {recipe_id}"
        )

    recipe = normalized_recipes.get(recipe_id, {})

    recipe.update({
        "id": recipe_id,
        "nameVi": name_vi,
        "nameEn": source["name"],
        "servings": source.get("servings"),
        "cookingTime": source.get("cookingTime"),
        "category": source.get("category"),
        "sourceUrl": source["sourceUrl"],
        "license": source["license"],
        "reviewed": False
    })

    normalized_ingredients = []

    for index, item in enumerate(ingredients):

        name_vi, name_en, quantity, unit = item

        normalized_ingredients.append({
            "sourceIndex": index,
            "nameVi": name_vi,
            "nameEn": name_en,
            "quantity": quantity,
            "unit": unit,
            "sourceText": source["ingredients"][index]
        })

    recipe["ingredients"] = normalized_ingredients

    if steps is not None:
        recipe["stepsVi"] = steps

    normalized_recipes[recipe_id] = recipe

    print("Fixed:", recipe["nameVi"])


# =====================================
# BREAKFAST WAFFLES
# =====================================

fix_recipe(
    recipe_id="recipe_0417",

    name_vi="Bánh waffle",

    ingredients=[
        ("Trứng gà", "eggs", 3, "piece"),
        ("Sữa", "milk", 1.5, "cup"),
        ("Bột mì", "wheat flour", 226.8, "g"),
        ("Bột nở", "baking powder", 2, "tsp"),
        ("Đường", "sugar", 1, "tbsp"),
        ("Muối", "salt", 0.5, "tsp"),
        ("Dầu thực vật", "vegetable oil", 0.25, "cup")
    ],

    steps=[
        "Trộn lòng đỏ trứng với sữa.",
        "Thêm bột mì, bột nở, đường, muối và trộn đều.",
        "Thêm dầu thực vật vào hỗn hợp.",
        "Đánh bông lòng trắng trứng rồi trộn nhẹ vào bột.",
        "Làm nóng máy nướng waffle.",
        "Đổ bột vào khuôn và nướng đến khi bánh vàng, chín đều.",
        "Lặp lại với phần bột còn lại."
    ]
)


# =====================================
# CHAPATI ZA MAJI
# =====================================

fix_recipe(
    recipe_id="recipe_0571",

    name_vi="Bánh kếp Chapati Za Maji",

    ingredients=[
        ("Sữa", "milk", 1, "cup"),
        ("Trứng gà", "eggs", 2, "piece"),
        ("Nước", "water", 0.5, "cup"),
        ("Bột mì đa dụng", "wheat flour", 1, "cup"),
        ("Đường trắng", "sugar", 1 / 3, "cup"),
        ("Muối", "salt", 1, "tsp"),
        ("Dầu cải", "canola oil", None, "unknown")
    ]
)


# =====================================
# CREPES
# =====================================

fix_recipe(
    recipe_id="recipe_0929",

    name_vi="Bánh crepe",

    ingredients=[
        ("Bột mì", "wheat flour", 500, "g"),
        ("Sữa", "milk", 1, "l"),
        ("Trứng gà", "eggs", 1, "piece"),
        ("Bơ", "butter", 50, "g"),
        ("Muối", "salt", 1, "pinch"),
        ("Dầu thực vật", "vegetable oil", None, "unknown")
    ]
)


# =====================================
# SAVE
# =====================================

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

    json.dump(
        list(normalized_recipes.values()),
        f,
        ensure_ascii=False,
        indent=2
    )

print("\nTotal normalized:", len(normalized_recipes))
print("Output:", OUTPUT_FILE)
