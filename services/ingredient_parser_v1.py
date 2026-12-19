import re
from fractions import Fraction


FRACTIONS = {
    "½": "1/2",
    "⅓": "1/3",
    "⅔": "2/3",
    "¼": "1/4",
    "¾": "3/4",
    "⅛": "1/8",
    "⅜": "3/8",
    "⅝": "5/8",
    "⅞": "7/8",
    "⅕": "1/5",
    "⅙": "1/6"
}


UNITS = {
    "grams": "g",
    "gram": "g",
    "g": "g",
    "kilograms": "kg",
    "kilogram": "kg",
    "kg": "kg",
    "milliliters": "ml",
    "millilitres": "ml",
    "ml": "ml",
    "liters": "l",
    "litres": "l",
    "liter": "l",
    "litre": "l",
    "l": "l",
    "cups": "cup",
    "cup": "cup",
    "tablespoons": "tbsp",
    "tablespoon": "tbsp",
    "tbsp": "tbsp",
    "teaspoons": "tsp",
    "teaspoon": "tsp",
    "tsp": "tsp",
    "pounds": "lb",
    "pound": "lb",
    "lbs": "lb",
    "lb": "lb",
    "pieces": "piece",
    "piece": "piece",
    "cloves": "clove",
    "clove": "clove",
    "slices": "slice",
    "slice": "slice",
    "pinches": "pinch",
    "pinch": "pinch"
}


COUNTABLE = {
    "egg", "eggs",
    "onion", "onions",
    "tomato", "tomatoes",
    "potato", "potatoes",
    "carrot", "carrots",
    "lemon", "lemons",
    "banana", "bananas",
    "apple", "apples"
}


def normalize_fractions(text):

    for symbol, value in FRACTIONS.items():

        # 1½ -> 1 1/2
        text = re.sub(
            rf"(?<=\d){symbol}",
            f" {value}",
            text
        )

        text = text.replace(symbol, value)

    return text


def parse_number(text):

    parts = text.strip().split()

    return float(
        sum(Fraction(part) for part in parts)
    )


def clean_name(name):

    name = re.sub(r"^\([^)]*\)\s*", "", name)

    name = name.strip(" ,.")

    # Bỏ phần hướng dẫn sơ chế sau dấu phẩy
    name = name.split(",")[0]

    return name.strip().lower()


def parse_ingredient(text):

    original = text

    text = normalize_fractions(text.strip())

    result = {
        "sourceText": original,
        "nameEn": clean_name(text),
        "quantity": None,
        "unit": "unknown",
        "parseStatus": "unknown"
    }

    number_pattern = (
        r"\d+\s+\d+/\d+"
        r"|\d+/\d+"
        r"|\d+(?:\.\d+)?"
    )

    match = re.match(
        rf"^({number_pattern})\s*(.*)$",
        text
    )

    if not match:
        return result

    quantity_text, remaining = match.groups()

    # Không tự đoán các khoảng như 2-3 hoặc 2 to 3
    if re.match(
        r"^\s*(?:[-–—]|to\b)",
        remaining,
        re.IGNORECASE
    ):
        return result

    try:
        quantity = parse_number(quantity_text)

    except (ValueError, ZeroDivisionError):
        return result

    if quantity <= 0:
        return result

    # Tách đơn vị
    for unit in sorted(UNITS, key=len, reverse=True):

        pattern = rf"^{re.escape(unit)}\b"

        unit_match = re.match(
            pattern,
            remaining,
            re.IGNORECASE
        )

        if unit_match:

            name = clean_name(
                remaining[unit_match.end():]
            )

            if not name:
                return result

            result.update({
                "nameEn": name,
                "quantity": quantity,
                "unit": UNITS[unit],
                "parseStatus": "parsed"
            })

            return result

    # Ví dụ: 3 eggs
    name = clean_name(remaining)

    if name in COUNTABLE:

        result.update({
            "nameEn": name,
            "quantity": quantity,
            "unit": "piece",
            "parseStatus": "parsed"
        })

    return result
