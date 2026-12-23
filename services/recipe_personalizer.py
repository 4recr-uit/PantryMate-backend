import json
import time

from typing import Literal

import ollama

from pydantic import create_model

from services.ingredient_matcher import normalize_name


MODEL = "qwen3:4b-instruct-2507-q4_K_M"

EXPIRY_THRESHOLD = 7

Focus = Literal["expiry", "inventory", "balanced"]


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

        if name not in urgent or days < urgent[name]:

            urgent[name] = days

    return urgent


# ====================================
# JOIN INGREDIENT NAMES
# ====================================

def join_names(names, language):

    names = list(dict.fromkeys(names))

    if not names:
        return ""

    if len(names) == 1:
        return names[0]

    conjunction = (
        " and "
        if language == "en"
        else " và "
    )

    return (
        ", ".join(names[:-1])
        + conjunction
        + names[-1]
    )


# ====================================
# WASTE REDUCTION
# ====================================

def build_waste_reduction(
    recipe,
    urgent,
    language
):

    verified = {}
    unverified = {}

    # ====================================
    # CLASSIFY URGENT INGREDIENTS
    # ====================================

    for ingredient in recipe["ingredients"]:

        canonical = ingredient["canonicalName"]

        status = ingredient["status"]

        if canonical not in urgent:
            continue

        detail = {
            "name": ingredient["name"],
            "daysUntilExpiry": urgent[canonical]
        }

        if status in [
            "sufficient",
            "insufficient"
        ]:

            verified[canonical] = detail

        elif status in [
            "incompatible_unit",
            "unknown_quantity"
        ]:

            unverified[canonical] = {
                **detail,
                "reason": status
            }

    # Nếu cùng một nguyên liệu có mục cần xác nhận,
    # ưu tiên thông báo thận trọng cho người dùng.
    for canonical in unverified:

        verified.pop(canonical, None)

    # ====================================
    # SORT BY EXPIRY
    # ====================================

    verified_details = sorted(
        verified.values(),
        key=lambda item: item["daysUntilExpiry"]
    )

    unverified_details = sorted(
        unverified.values(),
        key=lambda item: item["daysUntilExpiry"]
    )

    urgent_names = [
        item["name"]
        for item in verified_details
    ]

    # Kết hợp hai nhóm để xác định nguyên liệu
    # cần được ưu tiên nhắc đến nhất.
    all_urgent = [
        {
            **item,
            "verified": True
        }
        for item in verified_details
    ] + [
        {
            **item,
            "verified": False
        }
        for item in unverified_details
    ]

    all_urgent.sort(
        key=lambda item: (
            item["daysUntilExpiry"],
            not item["verified"]
        )
    )

    # ====================================
    # NO URGENT INGREDIENTS
    # ====================================

    if not all_urgent:

        tip = (
            "No matched ingredients nearing expiry."
            if language == "en"
            else "Không có nguyên liệu khớp đang sắp hết hạn."
        )

    else:

        first = all_urgent[0]

        name = first["name"]

        days = first["daysUntilExpiry"]

        is_verified = first["verified"]

        # ====================================
        # ENGLISH
        # ====================================

        if language == "en":

            expiry_text = (
                "expires today"
                if days == 0
                else (
                    f"expires in {days} "
                    f"day{'s' if days != 1 else ''}"
                )
            )

            if is_verified:

                tip = (
                    f"Prioritize {name}, as a matching "
                    f"batch {expiry_text}."
                )

            else:

                tip = (
                    f"{name.capitalize()} {expiry_text}. "
                    "Confirm the quantity and unit "
                    "before cooking."
                )

        # ====================================
        # VIETNAMESE
        # ====================================

        else:

            expiry_text = (
                "đến hạn hôm nay"
                if days == 0
                else f"chỉ còn {days} ngày đến hạn"
            )

            if is_verified:

                tip = (
                    f"Ưu tiên sử dụng lô {name} "
                    f"{expiry_text}."
                )

            else:

                tip = (
                    f"{name.capitalize()} {expiry_text}. "
                    "Hãy kiểm tra lại số lượng và "
                    "đơn vị trước khi chế biến."
                )

    return {
        "urgentIngredients": urgent_names,

        "urgentIngredientDetails": verified_details,

        "unverifiedUrgentIngredients": unverified_details,

        "tip": tip
    }


# ====================================
# COLLECT VERIFIED RECIPE FACTS
# ====================================

def collect_recipe_facts(recipe):

    available = []

    sufficient = []

    for ingredient in recipe["ingredients"]:

        status = ingredient["status"]

        if status in [
            "sufficient",
            "insufficient"
        ]:

            available.append(
                ingredient["name"]
            )

        if status == "sufficient":

            sufficient.append(
                ingredient["name"]
            )

    return {
        "availableIngredients": list(
            dict.fromkeys(available)
        ),

        "sufficientCount": len(sufficient),

        "totalIngredients": len(
            recipe["ingredients"]
        ),

        "missingCount": len(
            recipe["missingIngredients"]
        ),

        "needsReviewCount": len(
            recipe.get("needsReview", [])
        ),

        "urgentIngredients": (
            recipe["wasteReduction"][
                "urgentIngredients"
            ]
        )
    }


# ====================================
# BUILD VERIFIED PERSONALIZATION
# ====================================

def build_ai_reason(facts, focus, language):

    available = facts["availableIngredients"]

    urgent = facts["urgentIngredients"]

    sufficient = facts["sufficientCount"]

    total = facts["totalIngredients"]

    missing = facts["missingCount"]

    needs_review = facts["needsReviewCount"]

    available_text = join_names(
        available[:4],
        language
    )

    urgent_text = join_names(
        urgent[:4],
        language
    )

    # Không cho phép focus expiry nếu
    # không có dữ liệu nguyên liệu sắp hết hạn.
    if focus == "expiry" and not urgent:

        focus = "inventory"

    sentences = []

    # ====================================
    # ENGLISH RESPONSE
    # ====================================

    if language == "en":

        if focus == "expiry" and urgent_text:

            sentences.append(
                f"This recipe helps make use of "
                f"{urgent_text}, which are nearing expiry."
            )

        elif focus == "balanced" and urgent_text:

            sentences.append(
                f"This recipe matches ingredients "
                f"in your inventory, including "
                f"{urgent_text} nearing expiry."
            )

        elif available_text:

            sentences.append(
                f"This recipe can make use of "
                f"{available_text} from your inventory."
            )

        else:

            sentences.append(
                "This recipe was selected based on "
                "its relevance to your inventory."
            )

        sentences.append(
            f"You have sufficient quantities for "
            f"{sufficient}/{total} ingredient entries."
        )

        if missing > 0:

            sentences.append(
                f"{missing} ingredient entries "
                f"need to be purchased or supplemented."
            )

        if needs_review > 0:
            if needs_review == 1:

                sentences.append(
                    "1 ingredient entry requires confirmation."
                )
            else:
                sentences.append(
                    f"{needs_review} ingredient entries "
                    "require confirmation."
                )

    # ====================================
    # VIETNAMESE RESPONSE
    # ====================================

    else:

        if focus == "expiry" and urgent_text:

            sentences.append(
                f"Món ăn giúp tận dụng "
                f"{urgent_text} đang sắp hết hạn."
            )

        elif focus == "balanced" and urgent_text:

            sentences.append(
                f"Món ăn phù hợp với một phần "
                f"nguyên liệu hiện có, đồng thời "
                f"giúp tận dụng {urgent_text} "
                f"đang sắp hết hạn."
            )

        elif available_text:

            sentences.append(
                f"Món ăn có thể tận dụng "
                f"{available_text} hiện có trong kho."
            )

        else:

            sentences.append(
                "Món ăn được đề xuất dựa trên "
                "mức độ liên quan với nguyên liệu trong kho."
            )

        sentences.append(
            f"Bạn đã có đủ số lượng cho "
            f"{sufficient}/{total} mục nguyên liệu."
        )

        if missing > 0:

            sentences.append(
                f"Có {missing} mục nguyên liệu "
                f"cần mua thêm hoặc bổ sung."
            )

        if needs_review > 0:

            sentences.append(
                f"Có {needs_review} mục nguyên liệu "
                f"cần kiểm tra lại."
            )

    return " ".join(sentences), focus


# ====================================
# DEFAULT FOCUS
# ====================================

def choose_default_focus(facts):

    if facts["urgentIngredients"]:
        return "expiry"

    return "inventory"


# ====================================
# HYBRID PERSONALIZATION
# ====================================

def personalize_recipes(
    result,
    inventory,
    language="vi"
):

    if language not in ("vi", "en"):

        raise ValueError(
            "Unsupported recipe language"
        )

    recipes = result["recipes"]

    if not recipes:
        return result

    urgent = get_urgent_inventory(
        inventory
    )

    context = []

    facts_map = {}

    # ====================================
    # PYTHON DATA PROCESSING
    # ====================================

    for index, recipe in enumerate(
        recipes,
        start=1
    ):

        key = f"recipe_{index}"

        recipe["wasteReduction"] = (
            build_waste_reduction(
                recipe,
                urgent,
                language
            )
        )

        facts = collect_recipe_facts(
            recipe
        )

        facts_map[key] = facts

        context.append({
            "key": key,

            "name": recipe["name"],

            "availableIngredients": (
                facts["availableIngredients"][:5]
            ),

            "urgentIngredients": (
                facts["urgentIngredients"][:5]
            ),

            "sufficientCount": (
                facts["sufficientCount"]
            ),

            "totalIngredients": (
                facts["totalIngredients"]
            ),

            "missingCount": (
                facts["missingCount"]
            ),

            "needsReviewCount": (
                facts["needsReviewCount"]
            )
        })

    # ====================================
    # LLM RESPONSE SCHEMA
    # ====================================

    PersonalizationResponse = create_model(
        "PersonalizationResponse",
        **{
            f"recipe_{i}": (
                Focus,
                ...
            )
            for i in range(
                1,
                len(recipes) + 1
            )
        }
    )

    # ====================================
    # AI DECISION PROMPT
    # ====================================

    prompt = f"""
Choose the most useful recommendation focus
for each recipe.

Recipe data:

{json.dumps(context, ensure_ascii=False)}

Available focus options:

expiry:
Highlight ingredients nearing expiration.

inventory:
Highlight ingredients available in inventory.

balanced:
Highlight both inventory availability
and waste reduction.

Rules:
- Prefer expiry if urgent ingredients exist.
- Use inventory if no urgent ingredients exist.
- Choose one focus per recipe.
- Return only JSON using the provided schema.
- Do not generate recipe instructions.
- Do not generate explanations or quantities.
"""

    start = time.monotonic()

    focus_map = {}

    source = "llm+rules"

    # ====================================
    # QWEN3 REASONING
    # ====================================

    try:

        response = ollama.chat(

            model=MODEL,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are PantryMate's "
                        "recommendation decision assistant. "
                        "Select one valid focus "
                        "for every recipe."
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
                "num_ctx": 4096,
                "num_predict": max(128, len(recipes) * 24),
                "num_thread": 4
            },

            keep_alive="15m"
        )

        validated = (
            PersonalizationResponse
            .model_validate_json(
                response.message.content
            )
        )

        focus_map = validated.model_dump()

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

    except Exception as error:

        print(
            "Personalization failed:",
            error
        )

        source = "rules-fallback"

    # ====================================
    # BUILD FINAL VERIFIED RESPONSE
    # ====================================

    for index, recipe in enumerate(
        recipes,
        start=1
    ):

        key = f"recipe_{index}"

        facts = facts_map[key]

        focus = focus_map.get(
            key,
            choose_default_focus(facts)
        )

        reason, validated_focus = (
            build_ai_reason(
                facts,
                focus,
                language
            )
        )

        unverified_urgent = recipe["wasteReduction"][
            "unverifiedUrgentIngredients"
        ]

        if unverified_urgent:

            names = join_names(
                [
                    item["name"]
                    for item in unverified_urgent
                ],
                language
            )

            if language == "en":

                verb = (
                    "is"
                    if len(unverified_urgent) == 1
                    else "are"
                )

                reason += (
                    f" {names.capitalize()} {verb} "
                    "nearing expiry, but the usable "
                    "quantity requires confirmation."
                )

            else:

                reason += (
                    f" {names.capitalize()} đang sắp hết hạn, "
                    "nhưng cần xác nhận lại định lượng "
                    "trước khi chế biến."
                )

        recipe["aiReason"] = reason

        recipe["personalization"] = {
            "focus": validated_focus,
            "source": source
        }

    print(
        "Personalization source:",
        source
    )

    print(
        "Personalization time:",
        round(
            time.monotonic() - start,
            2
        ),
        "seconds"
    )

    return result
