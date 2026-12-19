import json
import time
import argparse
from pathlib import Path

import ollama
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent

CATALOG_FILE = (
    BASE_DIR / "data/processed/recipes_catalog.json"
)

CACHE_FILE = (
    BASE_DIR / "data/processed/recipe_translations_vi.json"
)

MODEL = "qwen3:4b-instruct-2507-q4_K_M"


class RecipeTranslation(BaseModel):

    nameVi: str

    stepsVi: list[str] = Field(min_length=1)

    ingredientsVi: list[str]


def translate_recipe(recipe):

    context = {
        "name": recipe["nameEn"],
        "ingredients": [
            ingredient["nameEn"]
            for ingredient in recipe["ingredients"]
        ],
        "steps": recipe["stepsEn"]
    }

    prompt = f"""
Dịch công thức nấu ăn sau sang tiếng Việt:

{json.dumps(context, ensure_ascii=False)}

Yêu cầu:

- Chỉ dịch nội dung, không sáng tạo công thức.
- Giữ đúng thứ tự nguyên liệu.
- Giữ đúng số lượng dòng nguyên liệu.
- Giữ đúng thứ tự các bước.
- Không bỏ qua các bước chế biến.
- Không tự thêm nguyên liệu.
- Trả về JSON theo schema.
"""

    response = ollama.chat(

        model=MODEL,

        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],

        format=RecipeTranslation.model_json_schema(),

        stream=False,

        options={
            "temperature": 0.1,
            "num_ctx": 4096,
            "num_predict": 1536,
            "num_thread": 4
        },

        keep_alive="10m"
    )

    result = (
        RecipeTranslation.model_validate_json(
            response.message.content
        ).model_dump()
    )

    if len(result["ingredientsVi"]) != len(
        recipe["ingredients"]
    ):

        raise ValueError("Ingredient count mismatch")

    if len(result["stepsVi"]) != len(
        recipe["stepsEn"]
    ):

        raise ValueError("Step count mismatch")

    result["reviewed"] = False

    return result


parser = argparse.ArgumentParser()

parser.add_argument(
    "--limit",
    type=int,
    default=3
)

parser.add_argument(
    "--all",
    action="store_true"
)

args = parser.parse_args()


with open(CATALOG_FILE, encoding="utf-8") as f:

    catalog = json.load(f)


if CACHE_FILE.exists():

    with open(CACHE_FILE, encoding="utf-8") as f:

        translations = json.load(f)

else:

    translations = {}


# Ưu tiên những món đã xuất hiện trong benchmark
target_names = [
    "Lemon Impossible Pie",
    "Kaiserschmarrn (Austrian Shredded Pancake)",
    "Tom Kha Kai",
    "Chicken Curry",
    "Taco Salad",
    "Binagoongan (Sautéed Pork with Shrimp Paste)",
    "Dirty Rice",
    "Inyama y'Isugi (Rwandan Grilled Pork)"
]


selected = [
    recipe for recipe in catalog

    if (
        args.all
        or recipe["nameEn"] in target_names
    )

    and recipe["language"] == "en"

    and recipe["id"] not in translations
]

if args.limit > 0:
    selected = selected[:args.limit]


print("Recipes to translate:", len(selected))


for index, recipe in enumerate(selected, start=1):

    print(
        f"\n[{index}/{len(selected)}] "
        f"{recipe['nameEn']}",
        flush=True
    )

    start = time.monotonic()

    try:

        translated = translate_recipe(recipe)

        translations[recipe["id"]] = translated

        temporary = CACHE_FILE.with_suffix(".tmp")

        with open(
            temporary,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                translations,
                f,
                ensure_ascii=False,
                indent=2
            )

        temporary.replace(CACHE_FILE)

        print("Status: Completed")

        print(
            f"Time: "
            f"{time.monotonic() - start:.2f}s"
        )

    except Exception as error:

        print("Status: Failed")

        print("Error:", error)


print("\n========== SUMMARY ==========")

print("Cached translations:", len(translations))

print("Output:", CACHE_FILE)
