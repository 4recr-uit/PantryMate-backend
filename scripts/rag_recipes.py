import json
import time

import ollama
from pydantic import BaseModel, Field, ValidationError

from hybrid_search import hybrid_search


MODEL = "qwen3:4b-instruct-2507-q4_K_M"
TOP_K = 3


# ==============================
# DATA MODELS
# ==============================

class Ingredient(BaseModel):
    name: str
    quantity: float | None = Field(ge=0)
    unit: str


class RecipeSuggestion(BaseModel):
    name: str
    description: str
    ingredients: list[Ingredient]
    missingIngredients: list[Ingredient]
    steps: list[str] = Field(
        min_length=1,
        max_length=5
    )


# ==============================
# LLM GENERATION
# ==============================

def generate_recipe(inventory, source):

    reference = {
        "name": source["name"],
        "servings": source.get("servings"),
        "ingredients": source["ingredients"],
        "steps": source["steps"]
    }

    prompt = f"""
Bạn là trợ lý nấu ăn của ứng dụng PantryMate.

Nguyên liệu hiện có:
{json.dumps(inventory, ensure_ascii=False)}

Công thức tham khảo:
{json.dumps(reference, ensure_ascii=False)}

Yêu cầu:

- Chỉ tạo một món ăn dựa trên công thức tham khảo.
- Trả lời bằng tiếng Việt.
- Ưu tiên nguyên liệu sắp hết hạn.
- Điều chỉnh khẩu phần phù hợp với nguyên liệu hiện có.
- Liệt kê toàn bộ nguyên liệu cần dùng.
- Liệt kê nguyên liệu còn thiếu trong missingIngredients.
- Không sử dụng nguyên liệu đã hết hạn.
- Mô tả món ăn bằng một câu ngắn.
- Hướng dẫn chế biến tối đa 5 bước ngắn gọn.
- Nếu không xác định được số lượng, sử dụng null.
- Chỉ trả về JSON theo schema.
"""

    # Thử tối đa 2 lần nếu JSON không hợp lệ
    for attempt in range(2):

        print(
            f"Generating recipe "
            f"(attempt {attempt + 1}/2)...",
            flush=True
        )

        start = time.monotonic()

        response = ollama.chat(
            model=MODEL,
            think=False,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "Bạn là trợ lý nấu ăn. "
                        "Chỉ tạo JSON ngắn gọn, chính xác "
                        "dựa trên dữ liệu được cung cấp."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            format=RecipeSuggestion.model_json_schema(),

            stream=False,

            options={
                "temperature": 0.1,
                "num_ctx": 4096,
                "num_predict": (
                    1024 if attempt == 0 else 1536
                ),
                "num_thread": 4
            },

            keep_alive="10m"
        )

        elapsed = time.monotonic() - start

        print(
            "Done reason:",
            response.done_reason
        )

        print(
            "Input tokens:",
            response.prompt_eval_count
        )

        print(
            "Output tokens:",
            response.eval_count
        )

        print(
            f"Generation time: {elapsed:.2f}s"
        )

        if response.eval_duration and response.eval_count:

            token_speed = (
                response.eval_count
                / (response.eval_duration / 1e9)
            )

            print(
                f"Generation speed: "
                f"{token_speed:.2f} tokens/s"
            )

        try:

            validated = RecipeSuggestion.model_validate_json(
                response.message.content
            )

            output = validated.model_dump()

            # Gán nguồn trực tiếp từ database
            output["sourceRecipeId"] = source["id"]
            output["sourceUrl"] = source["sourceUrl"]
            output["sourceName"] = source["name"]
            output["license"] = source["license"]

            return output

        except ValidationError as error:

            print("Invalid JSON:", error)

            if attempt == 0:
                print("Retrying with a shorter response...")

                prompt += (
                    "\nHãy trả lời ngắn hơn. "
                    "Không lặp lại nội dung. "
                    "Mỗi bước chế biến chỉ một câu."
                )

    raise RuntimeError(
        f"Cannot generate valid JSON for {source['name']}"
    )


# ==============================
# RAG PIPELINE
# ==============================

def suggest_recipes(inventory):

    total_start = time.monotonic()

    # Loại bỏ nguyên liệu hết hạn hoặc đã hết
    available = [
        item for item in inventory
        if item["daysUntilExpiry"] >= 0
        and item["quantity"] > 0
    ]

    if not available:
        return {"recipes": []}

    # Ưu tiên nguyên liệu sắp hết hạn
    available.sort(
        key=lambda item: item["daysUntilExpiry"]
    )

    query = ", ".join(
        item["name"] for item in available
    )

    # ------------------------------
    # Retrieval
    # ------------------------------

    print("\n========== RETRIEVAL ==========")

    retrieval_start = time.monotonic()

    results = hybrid_search(query)[:TOP_K]

    retrieval_time = (
        time.monotonic() - retrieval_start
    )

    print(
        f"Retrieval time: {retrieval_time:.2f}s"
    )

    if not results:
        return {"recipes": []}

    print(f"Retrieved recipes: {len(results)}")

    for index, result in enumerate(results, start=1):

        print(
            f"{index}. {result['recipe']['name']}"
        )

    # ------------------------------
    # Generation
    # ------------------------------

    generated_recipes = []

    total_recipes = len(results)

    for index, result in enumerate(results, start=1):

        source = result["recipe"]

        print(
            f"\n========== "
            f"RECIPE {index}/{total_recipes}"
            f" =========="
        )

        print("Source:", source["name"])

        recipe = generate_recipe(
            inventory=available,
            source=source
        )

        generated_recipes.append(recipe)

        print("Status: Completed", flush=True)

    total_time = time.monotonic() - total_start

    print("\n========== SUMMARY ==========")
    print(f"Generated recipes: {len(generated_recipes)}")
    print(f"Total response time: {total_time:.2f}s")

    return {
        "recipes": generated_recipes
    }


# ==============================
# TESTING
# ==============================

if __name__ == "__main__":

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

    result = suggest_recipes(inventory)

    print("\n========== FINAL JSON ==========")

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )
    )
