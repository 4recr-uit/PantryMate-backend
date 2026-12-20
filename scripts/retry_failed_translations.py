import argparse
import json
import time
from pathlib import Path

import ollama
from pydantic import ConfigDict, Field, create_model


BASE_DIR = Path(__file__).resolve().parent.parent

CATALOG_FILE = (
    BASE_DIR / "data/processed/recipes_catalog.json"
)

CACHE_FILE = (
    BASE_DIR / "data/processed/recipe_translations_vi.json"
)

MODEL = "qwen3:4b-instruct-2507-q4_K_M"

NUM_THREADS = 4
NUM_CTX = 4096
NUM_PREDICT = 1536

INGREDIENT_BATCH_SIZE = 6
STEP_BATCH_SIZE = 3


def load_json(path):

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_cache(translations):

    temporary = CACHE_FILE.with_suffix(".retry.tmp")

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


def translate_batch(items, content_type):

    if not items:
        return {}

    # Dynamic JSON Schema:
    # mỗi phần tử có một key bắt buộc riêng.

    schema = create_model(
        "TranslationBatch",
        __config__=ConfigDict(extra="forbid"),
        **{
            key: (
                str,
                Field(min_length=1)
            )
            for key in items
        }
    )

    prompt = f"""
Dịch dữ liệu {content_type} sau sang tiếng Việt:

{json.dumps(items, ensure_ascii=False)}

Yêu cầu:

- Giữ nguyên tất cả key JSON.
- Dịch riêng nội dung của từng key.
- Không gộp nhiều phần tử thành một.
- Không bỏ qua bất kỳ phần tử nào.
- Không thêm nguyên liệu hoặc bước chế biến.
- Giữ nguyên thông tin định lượng, nhiệt độ
  và thời gian nếu có.
- Giữ nguyên ý nghĩa công thức.
- Chỉ trả về JSON đúng schema.
"""

    response = ollama.chat(
        model=MODEL,

        messages=[
            {
                "role": "system",
                "content": (
                    "Bạn là biên dịch viên công thức "
                    "nấu ăn Anh - Việt. "
                    "Chỉ dịch nội dung được cung cấp."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        format=schema.model_json_schema(),

        stream=False,

        options={
            "temperature": 0.1,
            "num_ctx": NUM_CTX,
            "num_predict": NUM_PREDICT,
            "num_thread": NUM_THREADS
        },

        keep_alive="10m"
    )

    if response.done_reason == "length":
        raise ValueError("LLM output truncated")

    validated = schema.model_validate_json(
        response.message.content
    )

    result = validated.model_dump()

    if set(result) != set(items):
        raise ValueError("Translation keys mismatch")

    if not all(
        value.strip()
        for value in result.values()
    ):
        raise ValueError("Empty translation")

    return {
        key: value.strip()
        for key, value in result.items()
    }


def translate_with_fallback(items, content_type):

    if not items:
        return {}

    try:

        return translate_batch(
            items,
            content_type
        )

    except Exception as error:

        print(
            f"Batch failed: {error}",
            flush=True
        )

        entries = list(items.items())

        # Nếu chỉ còn một phần tử,
        # thử lại thêm một lần.

        if len(entries) == 1:

            print(
                f"Retrying single item: {entries[0][0]}",
                flush=True
            )

            time.sleep(1)

            return translate_batch(
                items,
                content_type
            )

        # Chia đôi nhóm bị lỗi.

        midpoint = len(entries) // 2

        left = dict(entries[:midpoint])
        right = dict(entries[midpoint:])

        print(
            f"Splitting batch: "
            f"{len(left)} + {len(right)}",
            flush=True
        )

        translated_left = translate_with_fallback(
            left,
            content_type
        )

        translated_right = translate_with_fallback(
            right,
            content_type
        )

        return {
            **translated_left,
            **translated_right
        }


def translate_list(values, prefix, batch_size):

    translated = {}

    for start in range(
        0,
        len(values),
        batch_size
    ):

        end = min(
            start + batch_size,
            len(values)
        )

        batch = {
            f"{prefix}_{index}": values[index]
            for index in range(start, end)
        }

        print(
            f"Translating {prefix}: "
            f"{start + 1}-{end}/{len(values)}",
            flush=True
        )

        translated.update(
            translate_with_fallback(
                batch,
                prefix
            )
        )

    # Khôi phục đúng thứ tự ban đầu.

    return [
        translated[f"{prefix}_{index}"]
        for index in range(len(values))
    ]


def translate_recipe(recipe):

    ingredients_en = [
        ingredient["nameEn"]
        for ingredient in recipe["ingredients"]
    ]

    steps_en = recipe["stepsEn"]

    # 1. Dịch tên món.

    title = translate_with_fallback(
        {"nameVi": recipe["nameEn"]},
        "tên món ăn"
    )

    # 2. Dịch nguyên liệu theo nhóm.

    ingredients_vi = translate_list(
        ingredients_en,
        prefix="ingredient",
        batch_size=INGREDIENT_BATCH_SIZE
    )

    # 3. Dịch hướng dẫn theo nhóm.

    steps_vi = translate_list(
        steps_en,
        prefix="step",
        batch_size=STEP_BATCH_SIZE
    )

    # 4. Kiểm tra lần cuối.

    if len(ingredients_vi) != len(ingredients_en):
        raise ValueError("Ingredient count mismatch")

    if len(steps_vi) != len(steps_en):
        raise ValueError("Step count mismatch")

    if not steps_vi:
        raise ValueError("Recipe has no steps")

    return {
        "nameVi": title["nameVi"],
        "ingredientsVi": ingredients_vi,
        "stepsVi": steps_vi,
        "reviewed": False
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="0 means retry all missing recipes"
    )

    args = parser.parse_args()

    if args.limit < 0:
        parser.error("--limit must be >= 0")

    catalog = load_json(CATALOG_FILE)
    translations = load_json(CACHE_FILE)

    # Chỉ chọn công thức chưa được dịch.

    selected = [
        recipe
        for recipe in catalog
        if recipe["language"] == "en"
        and recipe["id"] not in translations
    ]

    total_missing = len(selected)

    if args.limit > 0:
        selected = selected[:args.limit]

    print("========== RETRY TRANSLATION ==========")
    print("Catalog size:", len(catalog))
    print("Existing translations:", len(translations))
    print("Missing translations:", total_missing)
    print("Selected recipes:", len(selected))
    print("CPU threads:", NUM_THREADS)

    completed = 0
    failed = []

    total_start = time.monotonic()

    for index, recipe in enumerate(
        selected,
        start=1
    ):

        print(
            f"\n[{index}/{len(selected)}] "
            f"{recipe['nameEn']}",
            flush=True
        )

        start = time.monotonic()

        try:

            translated = translate_recipe(recipe)

            # Chỉ lưu sau khi hoàn thành
            # toàn bộ công thức.

            updated_cache = dict(translations)

            updated_cache[recipe["id"]] = translated

            save_cache(updated_cache)

            translations = updated_cache

            completed += 1

            print("Status: Completed")

            print(
                f"Time: "
                f"{time.monotonic() - start:.2f}s"
            )

        except Exception as error:

            failed.append({
                "id": recipe["id"],
                "name": recipe["nameEn"],
                "error": str(error)
            })

            print("Status: Failed")
            print("Error:", error)

    remaining = sum(
        recipe["language"] == "en"
        and recipe["id"] not in translations
        for recipe in catalog
    )

    print("\n========== SUMMARY ==========")

    print("New translations:", completed)
    print("Failed:", len(failed))
    print("Cached translations:", len(translations))
    print("Remaining untranslated:", remaining)

    print(
        f"Total time: "
        f"{time.monotonic() - total_start:.2f}s"
    )

    if failed:

        print("\nFailed recipes:")

        for recipe in failed:
            print(
                recipe["id"],
                recipe["name"],
                recipe["error"]
            )

    print("Output:", CACHE_FILE)


if __name__ == "__main__":
    main()
