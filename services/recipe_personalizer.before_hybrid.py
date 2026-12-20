import json
import time

import ollama

from pydantic import Field, create_model

from services.ingredient_matcher import normalize_name


MODEL = "qwen3:4b-instruct-2507-q4_K_M"

EXPIRY_THRESHOLD = 7


# ====================================
# FIND URGENT INVENTORY
# ====================================

def get_urgent_inventory(inventory):

    urgent = {}

    for item in inventory:

        days = item["daysUntilExpiry"]

        if item["quantity"] <= 0:
            continue

        if not 0 <= days <= EXPIRY_THRESHOLD:
            continue

        name = normalize_name(item["name"])

        # Nếu có nhiều lô cùng nguyên liệu,
        # giữ hạn sử dụng gần nhất.
        if name not in urgent or days < urgent[name]:

            urgent[name] = days

    return urgent


# ====================================
# WASTE REDUCTION
# ====================================

def build_waste_reduction(recipe, urgent, language):

    details = {}

    for ingredient in recipe["ingredients"]:

        canonical = ingredient["canonicalName"]

        status = ingredient["status"]

        if canonical not in urgent:
            continue

        if status not in ["sufficient", "insufficient"]:
            continue

        details[canonical] = {
            "name": ingredient["name"],
            "daysUntilExpiry": urgent[canonical]
        }

    details = sorted(
        details.values(),
        key=lambda item: item["daysUntilExpiry"]
    )

    names = [
        item["name"]
        for item in details
    ]

    if not details:

        tip = (
            "No matched ingredients nearing expiry."
            if language == "en"
            else "Không có nguyên liệu khớp đang sắp hết hạn."
        )

    else:

        first = details[0]

        name = first["name"]

        days = first["daysUntilExpiry"]

        if language == "en":

            expiry_text = (
                "expires today"
                if days == 0
                else f"expires in {days} day{'s' if days != 1 else ''}"
            )

            tip = (
                f"Prioritize {name}, as a matching "
                f"batch {expiry_text}."
            )

        else:

            expiry_text = (
                "đến hạn hôm nay"
                if days == 0
                else f"chỉ còn {days} ngày đến hạn"
            )

            tip = (
                f"Ưu tiên sử dụng lô {name} "
                f"{expiry_text}."
            )

    return {
        "urgentIngredients": names,
        "urgentIngredientDetails": details,
        "tip": tip
    }


# ====================================
# FALLBACK REASON
# ====================================

def build_fallback_reason(recipe, language):

    description = recipe["description"]

    tip = recipe["wasteReduction"]["tip"]

    missing_count = len(
        recipe["missingIngredients"]
    )

    if language == "en":

        return (
            f"{description} "
            f"{tip} "
            f"{missing_count} ingredient entries "
            f"need to be purchased or supplemented."
        )

    return (
        f"{description} "
        f"{tip} "
        f"Có {missing_count} mục nguyên liệu "
        f"cần mua thêm hoặc bổ sung."
    )


# ====================================
# AI PERSONALIZATION
# ====================================

def personalize_recipes(
    result,
    inventory,
    language="vi"
):

    recipes = result["recipes"]

    if not recipes:
        return result

    target_language = (
        "English"
        if language == "en"
        else "Vietnamese"
    )

    urgent = get_urgent_inventory(inventory)

    # ====================================
    # DYNAMIC JSON SCHEMA
    # ====================================

    PersonalizationResponse = create_model(
        "PersonalizationResponse",
        **{
            f"recipe_{i}": (
                str,
                Field(
                    min_length=1,
                    max_length=400
                )
            )
            for i in range(1, len(recipes) + 1)
        }
    )

    context = []

    # ====================================
    # PREPARE RECIPE CONTEXT
    # ====================================

    for index, recipe in enumerate(
        recipes,
        start=1
    ):

        sufficient = []

        for ingredient in recipe["ingredients"]:

            if ingredient["status"] == "sufficient":

                sufficient.append(
                    ingredient["name"]
                )

        waste_reduction = build_waste_reduction(
            recipe,
            urgent,
            language
        )

        recipe["wasteReduction"] = waste_reduction

        missing = [
            ingredient["name"]
            for ingredient in recipe["missingIngredients"]
        ]

        context.append({
            "key": f"recipe_{index}",

            "name": recipe["name"],

            "sufficientIngredients": sufficient[:6],

            "sufficientCount": len(sufficient),

            "totalIngredients": len(
                recipe["ingredients"]
            ),

            "urgentIngredients": (
                waste_reduction[
                    "urgentIngredientDetails"
                ][:5]
            ),

            "missingIngredients": missing[:3],

            "missingCount": len(missing),

            "needsReviewCount": len(
                recipe.get("needsReview", [])
            )
        })

    # ====================================
    # EXPECTED JSON FORMAT
    # ====================================

    expected_format = {
        f"recipe_{i}": (
            "Detailed recommendation reason"
            if language == "en"
            else "Lý do đề xuất món ăn chi tiết"
        )
        for i in range(1, len(recipes) + 1)
    }

    # ====================================
    # PROMPT
    # ====================================

    prompt = f"""
You are PantryMate's recipe recommendation assistant.

Recipe data:

{json.dumps(context, ensure_ascii=False)}

Explain why each recipe was recommended.

Rules:
- Write in {target_language}.
- Write 2 concise, natural sentences per recipe.
- Aim for 30-45 words.
- Explain how the recipe can utilize available ingredients.
- Prioritize ingredients nearing expiry when provided.
- Mention expiry days only when supplied.
- If ingredients are missing, explain the limitations neutrally.
- Do not describe a recommended recipe as unsuitable.
- Do not exaggerate recipe suitability.
- Do not claim that all required ingredients are available.
- Do not invent quantities or ingredient counts.
- Do not suggest substitutions.
- Do not modify the recipe.
- Use the exact recipe keys.
- Return only JSON.

When writing Vietnamese:
- Use natural Vietnamese.
- Use "nguyên liệu sắp hết hạn".
- Avoid "nguyên liệu cấp bách".

Format:

{json.dumps(expected_format, ensure_ascii=False)}
"""

    start = time.monotonic()

    # ====================================
    # GENERATE PERSONALIZATION
    # ====================================

    try:

        response = ollama.chat(
            model=MODEL,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are PantryMate's assistant. "
                        f"Respond only in {target_language}. "
                        "Use only the provided data. "
                        "Focus on recipe suitability and "
                        "reducing food waste. "
                        "Follow the JSON schema."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            format=(
                PersonalizationResponse
                .model_json_schema()
            ),

            stream=False,

            options={
                "temperature": 0.1,
                "num_ctx": 2048,
                "num_predict": 384,
                "num_thread": 4
            },

            keep_alive="10m"
        )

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

        validated = (
            PersonalizationResponse
            .model_validate_json(
                response.message.content
            )
        )

        for index, recipe in enumerate(
            recipes,
            start=1
        ):

            key = f"recipe_{index}"

            recipe["aiReason"] = getattr(
                validated,
                key
            )

        print(
            "Personalization time:",
            round(
                time.monotonic() - start,
                2
            ),
            "seconds"
        )

    except Exception as error:

        print(
            "Personalization failed:",
            error
        )

        # Nếu Ollama lỗi, vẫn trả về dữ liệu
        # personalization được xây dựng bằng Python.
        for recipe in recipes:

            recipe["aiReason"] = build_fallback_reason(
                recipe,
                language
            )

    return result
