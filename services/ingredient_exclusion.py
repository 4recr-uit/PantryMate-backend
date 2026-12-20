import json
import re
import unicodedata

from pathlib import Path

from services.ingredient_matcher import normalize_name


BASE_DIR = Path(__file__).resolve().parent.parent

ALIASES_FILE = (
    BASE_DIR / "data/processed/ingredient_aliases.json"
)

with ALIASES_FILE.open(encoding="utf-8") as f:
    ALIASES = json.load(f)


def normalize_text(value):

    value = unicodedata.normalize(
        "NFKC",
        str(value)
    ).casefold()

    value = re.sub(
        r"[\W_]+",
        " ",
        value
    )

    return " ".join(value.split())


# ====================================
# BUILD EXCLUSION PATTERNS
# ====================================

def build_exclusion_patterns(excluded_ingredients):

    terms = set()

    for ingredient in excluded_ingredients:

        if not ingredient.strip():
            continue

        canonical = normalize_name(ingredient)

        terms.add(normalize_text(ingredient))
        terms.add(normalize_text(canonical))

        # Mở rộng các tên đồng nghĩa trong từ điển
        for alias_canonical, variants in ALIASES.items():

            if (
                normalize_name(alias_canonical)
                != canonical
            ):
                continue

            terms.add(normalize_text(alias_canonical))

            for variant in variants:
                terms.add(normalize_text(variant))

    terms.discard("")

    if not terms:
        return None

    # Khớp theo từ hoặc cụm từ,
    # không khớp nhầm "egg" với "eggplant".
    expression = "|".join(
        re.escape(term)
        for term in sorted(
            terms,
            key=len,
            reverse=True
        )
    )

    return re.compile(
        rf"(?<!\w)(?:{expression})(?!\w)"
    )


# ====================================
# CHECK TEXT
# ====================================

def contains_excluded_ingredient(value, pattern):

    if pattern is None or not value:
        return False

    return bool(
        pattern.search(
            normalize_text(value)
        )
    )


# ====================================
# FILTER INVENTORY
# ====================================

def filter_inventory(inventory, pattern):

    if pattern is None:
        return inventory

    return [
        item
        for item in inventory
        if not contains_excluded_ingredient(
            item["name"],
            pattern
        )
        and not contains_excluded_ingredient(
            normalize_name(item["name"]),
            pattern
        )
    ]


# ====================================
# CHECK RECIPE
# ====================================

def recipe_contains_excluded(recipe, pattern):

    if pattern is None:
        return False

    fields = [
        "nameEn",
        "nameVi",
        "canonicalName",
        "sourceText"
    ]

    for ingredient in recipe.get("ingredients", []):

        for field in fields:

            value = ingredient.get(field)

            if contains_excluded_ingredient(
                value,
                pattern
            ):
                return True

        name_en = ingredient.get("nameEn")

        if name_en and contains_excluded_ingredient(
            normalize_name(name_en),
            pattern
        ):
            return True

    # Kiểm tra bổ sung tên món
    for field in ["nameEn", "nameVi"]:

        if contains_excluded_ingredient(
            recipe.get(field),
            pattern
        ):
            return True

    # Kiểm tra các nguyên liệu có thể xuất hiện
    # trong hướng dẫn nhưng bị bỏ sót khi parsing
    for field in ["stepsEn", "stepsVi", "notes"]:

        for line in recipe.get(field) or []:

            if contains_excluded_ingredient(
                line,
                pattern
            ):
                return True

    return False
