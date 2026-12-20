import json
import time

import ollama
from pydantic import Field, create_model

from services.ingredient_matcher import normalize_name


MODEL = "qwen3:4b-instruct-2507-q4_K_M"


def personalize_recipes(result, inventory):

    recipes = result["recipes"]

    if not recipes:
        return result

    # Tạo JSON Schema theo số lượng món ăn
    PersonalizationResponse = create_model(
        "PersonalizationResponse",
        **{
            f"recipe_{i}": (
                str,
                Field(min_length=1, max_length=150)
            )
            for i in range(1, len(recipes) + 1)
        }
    )

    # Nguyên liệu sắp hết hạn
    urgent = {
        normalize_name(item["name"]): item["name"]
        for item in inventory
        if 0 <= item["daysUntilExpiry"] <= 7
        and item["quantity"] > 0
    }

    context = []

    for index, recipe in enumerate(recipes, start=1):

        sufficient = []
        urgent_used = []
        missing = []

        for ingredient in recipe["ingredients"]:

            name = ingredient["canonicalName"]
            status = ingredient["status"]

            if status == "sufficient":
                sufficient.append(ingredient["name"])

            if (
                name in urgent
                and status in ["sufficient", "insufficient"]
            ):
                urgent_used.append(ingredient["name"])

        for ingredient in recipe["missingIngredients"]:
            missing.append(ingredient["name"])

        context.append({
            "key": f"recipe_{index}",
            "name": recipe["name"],
            "sufficient": sufficient,
            "urgentIngredients": urgent_used,
            "missing": missing
        })

    expected_format = {
        f"recipe_{i}": "Lý do đề xuất ngắn gọn"
        for i in range(1, len(recipes) + 1)
    }

    prompt = f"""
Dữ liệu món ăn:

{json.dumps(context, ensure_ascii=False)}

Viết một câu tiếng Việt ngắn giải thích
vì sao mỗi món ăn được đề xuất.

Yêu cầu:

- Ưu tiên nguyên liệu sắp hết hạn.
- Không tự tạo thêm thông tin.
- Không thay đổi công thức.
- Mỗi lý do tối đa 20 từ.
- Sử dụng đúng key của từng món.
- Không trả về array hoặc recipeIndex.
- Chỉ trả về JSON.

Định dạng:

{json.dumps(expected_format, ensure_ascii=False)}
"""

    start = time.monotonic()

    try:

        response = ollama.chat(
            model=MODEL,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "Bạn là trợ lý PantryMate. "
                        "Trả lời ngắn gọn, đúng dữ liệu "
                        "và đúng JSON Schema."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            format=PersonalizationResponse.model_json_schema(),

            stream=False,

            options={
                "temperature": 0.1,
                "num_ctx": 2048,
                "num_predict": 256,
                "num_thread": 4
            },

            keep_alive="5m"
        )

        # Debug
        print("Done reason:", response.done_reason)
        print("Output tokens:", response.eval_count)

        validated = (
            PersonalizationResponse.model_validate_json(
                response.message.content
            )
        )

        # Gán lý do cho từng món
        for index, recipe in enumerate(recipes, start=1):

            key = f"recipe_{index}"

            recipe["aiReason"] = getattr(
                validated,
                key
            )

        print(
            "Personalization time:",
            round(time.monotonic() - start, 2),
            "seconds"
        )

    except Exception as error:

        print("Personalization failed:", error)

        # Fallback nếu LLM gặp lỗi
        for recipe in recipes:

            recipe["aiReason"] = recipe["description"]

    return result
