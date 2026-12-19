import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

ALIASES_FILE = (
    BASE_DIR / "data/processed/ingredient_aliases.json"
)


with open(ALIASES_FILE, encoding="utf-8") as f:
    aliases = json.load(f)


new_aliases = {

    "chicken breast": [
        "ức gà",
        "chicken breast",
        "chicken breasts"
    ],

    "chicken thigh": [
        "đùi gà",
        "chicken thigh",
        "chicken thighs"
    ],

    "ground pork": [
        "thịt heo xay",
        "ground pork",
        "minced pork"
    ],

    "ground beef": [
        "thịt bò xay",
        "ground beef",
        "minced beef"
    ],

    "fish": [
        "cá",
        "fish"
    ],

    "salmon": [
        "cá hồi",
        "salmon"
    ],

    "cabbage": [
        "bắp cải",
        "cabbage"
    ],

    "spinach": [
        "rau bina",
        "cải bó xôi",
        "spinach"
    ],

    "mushroom": [
        "nấm",
        "mushroom",
        "mushrooms"
    ],

    "ginger": [
        "gừng",
        "ginger"
    ],

    "green onion": [
        "hành lá",
        "green onion",
        "green onions",
        "spring onion",
        "spring onions",
        "scallion",
        "scallions"
    ],

    "black pepper": [
        "tiêu đen",
        "black pepper",
        "ground black pepper",
        "freshly-ground black pepper"
    ],

    "soy sauce": [
        "nước tương",
        "xì dầu",
        "soy sauce"
    ],

    "vegetable oil": [
        "dầu ăn",
        "dầu thực vật",
        "vegetable oil"
    ],

    "olive oil": [
        "dầu ô liu",
        "olive oil"
    ],

    "canola oil": [
        "dầu cải",
        "canola oil"
    ],

    "baking powder": [
        "bột nở",
        "baking powder"
    ],

    "water": [
        "nước",
        "water"
    ],

    "sugar": [
        "đường",
        "đường trắng",
        "sugar",
        "white sugar",
        "granulated sugar",
        "white granulated sugar"
    ],

    "butter": [
        "bơ",
        "butter",
        "melted butter"
    ],

    "lime": [
        "chanh xanh",
        "lime",
        "limes"
    ],

    "lemon": [
        "chanh vàng",
        "lemon",
        "lemons"
    ],

    "banana": [
        "chuối",
        "banana",
        "bananas"
    ],

    "apple": [
        "táo",
        "apple",
        "apples"
    ],

    "coconut milk": [
        "nước cốt dừa",
        "coconut milk"
    ]
}


for canonical, variants in new_aliases.items():

    old_variants = aliases.get(canonical, [])

    aliases[canonical] = sorted(
        set(old_variants + variants)
    )


with open(ALIASES_FILE, "w", encoding="utf-8") as f:

    json.dump(
        aliases,
        f,
        ensure_ascii=False,
        indent=2
    )


print("Total ingredient groups:", len(aliases))
print("Output:", ALIASES_FILE)
