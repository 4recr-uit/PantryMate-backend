import json
import time
from pathlib import Path
from typing import Literal

import ollama
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data/processed/recipes_cleaned.json"
)

OUTPUT_FILE = (
    BASE_DIR / "data/processed/recipes_normalized_vi.json"
)

MODEL = "qwen3:4b-instruct-2507-q4_K_M"


# ===================================
# DATA SCHEMA
# ===================================

class NormalizedIngredient(BaseModel):

    sourceIndex: int
    nameVi: str
    nameEn: str

    quantity: float | None = Field(ge=0)

    unit: Literal[
        "g",
        "kg",
        "ml",
        "l",
        "cup",
        "tsp",
        "tbsp",
        "piece",
        "clove",
        "slice",
        "pinch",
        "unknown"
    ]


class NormalizedRecipe(BaseModel):

    nameVi: str

    ingredients: list[NormalizedIngredient]

    stepsVi: list[str] = Field(min_length=1)


# ===================================
# NORMALIZE ONE RECIPE
# ===================================

def normalize_recipe(recipe):

    reference = {
        "name": recipe["name"],
        "servings": recipe.get("servings"),
        "ingredients": [
            {
                "index": index,
                "text": ingredient
            }
            for index, ingredient in enumerate(
                recipe["ingredients"]
            )
        ],
        "steps": recipe["steps"]
    }

    prompt = f"""
Bạn là hệ thống chuẩn hóa dữ liệu công thức nấu ăn.

Dữ liệu công thức gốc:

{json.dumps(reference, ensure_ascii=False)}

Yêu cầu:

1. Dịch tên món ăn sang tiếng Việt.
2. Trích xuất tất cả nguyên liệu.
3. Giữ nguyên sourceIndex của từng nguyên liệu.
4. nameVi là tên nguyên liệu tiếng Việt.
5. nameEn là tên nguyên liệu chuẩn tiếng Anh.
6. Tách số lượng và đơn vị.
7. Không được thay đổi khẩu phần.
8. Không tự tạo thêm nguyên liệu.
9. Nếu số lượng không rõ ràng, trả về null.
10. Một công thức có cả định lượng metric và cup
    thì ưu tiên định lượng metric có sẵn.
11. Không tự quy đổi cup thành gram.
12. Dịch hướng dẫn chế biến chính xác sang tiếng Việt.
13. Không tự bổ sung bước chế biến.
14. Chỉ trả về JSON hợp lệ theo schema.
"""

    response = ollama.chat(

        model=MODEL,

        messages=[
            {
                "role": "system",
                "content": (
                    "Bạn chuẩn hóa dữ liệu. "
                    "Không sáng tạo công thức mới."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        format=NormalizedRecipe.model_json_schema(),

        stream=False,

        options={
            "temperature": 0.1,
            "num_ctx": 4096,
            "num_predict": 1536,
            "num_thread": 4
        },

        keep_alive="10m"
    )

    normalized = NormalizedRecipe.model_validate_json(
        response.message.content
    )

    output = normalized.model_dump()

    # Kiểm tra không bị mất nguyên liệu
    expected_indexes = list(
        range(len(recipe["ingredients"]))
    )

    received_indexes = sorted(
        item["sourceIndex"]
        for item in output["ingredients"]
    )

    if received_indexes != expected_indexes:

        raise ValueError(
            "Missing or invalid ingredient indexes"
        )

    # Giữ nguyên dữ liệu gốc để đối chiếu
    for ingredient in output["ingredients"]:

        source_index = ingredient["sourceIndex"]

        ingredient["sourceText"] = (
            recipe["ingredients"][source_index]
        )

    output["id"] = recipe["id"]
    output["nameEn"] = recipe["name"]
    output["servings"] = recipe.get("servings")
    output["cookingTime"] = recipe.get("cookingTime")
    output["category"] = recipe.get("category")
    output["sourceUrl"] = recipe["sourceUrl"]
    output["license"] = recipe["license"]

    # Chưa được con người kiểm tra
    output["reviewed"] = False

    return output


# ===================================
# SAVE CHECKPOINT
# ===================================

def save_recipes(recipes):

    temp_file = OUTPUT_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as f:

        json.dump(
            recipes,
            f,
            ensure_ascii=False,
            indent=2
        )

    temp_file.replace(OUTPUT_FILE)


# ===================================
# MAIN
# ===================================

def main():

    with open(INPUT_FILE, encoding="utf-8") as f:

        recipes = json.load(f)

    if OUTPUT_FILE.exists():

        with open(OUTPUT_FILE, encoding="utf-8") as f:

            normalized_recipes = json.load(f)

    else:

        normalized_recipes = []

    processed_ids = {
        recipe["id"]
        for recipe in normalized_recipes
    }

    # Kiểm thử trước với 3 món đã biết
    target_names = [
        "Breakfast Waffles",
        "Crêpes II",
        "Chapati Za Maji (Tanzanian Pancakes)"
    ]

    selected = [
        recipe for recipe in recipes
        if recipe["name"] in target_names
    ]

    print("Selected recipes:", len(selected))

    if len(selected) < len(target_names):

        print("Warning: Some target recipes not found")

    for index, recipe in enumerate(selected, start=1):

        if recipe["id"] in processed_ids:

            print("Skipped:", recipe["name"])
            continue

        print(
            f"\n[{index}/{len(selected)}] "
            f"Processing: {recipe['name']}",
            flush=True
        )

        start = time.monotonic()

        try:

            result = normalize_recipe(recipe)

            normalized_recipes.append(result)

            save_recipes(normalized_recipes)

            elapsed = time.monotonic() - start

            print("Status: Completed")
            print(f"Time: {elapsed:.2f}s")

        except Exception as error:

            print("Status: Failed")
            print("Error:", error)

            continue

    print("\n========== SUMMARY ==========")

    print(
        "Normalized recipes:",
        len(normalized_recipes)
    )

    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":

    main()
