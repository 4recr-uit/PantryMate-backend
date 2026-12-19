import re
from fractions import Fraction


FRACTIONS = {
    "½": "1/2",
    "⅓": "1/3",
    "⅔": "2/3",
    "¼": "1/4",
    "¾": "3/4",
    "⅕": "1/5",
    "⅖": "2/5",
    "⅗": "3/5",
    "⅘": "4/5",
    "⅙": "1/6",
    "⅚": "5/6",
    "⅛": "1/8",
    "⅜": "3/8",
    "⅝": "5/8",
    "⅞": "7/8"
}


UNITS = {

    # Khối lượng
    "grams": "g",
    "gram": "g",
    "g": "g",

    "kilograms": "kg",
    "kilogram": "kg",
    "kg": "kg",

    "ounces": "oz",
    "ounce": "oz",
    "oz": "oz",

    "pounds": "lb",
    "pound": "lb",
    "lbs": "lb",
    "lb": "lb",

    # Thể tích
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
    "tbs": "tbsp",

    "teaspoons": "tsp",
    "teaspoon": "tsp",
    "tsp": "tsp",

    # Số lượng
    "pieces": "piece",
    "piece": "piece",
    "each": "piece",
    "ea": "piece",

    "cloves": "clove",
    "clove": "clove",

    "slices": "slice",
    "slice": "slice",

    "pinches": "pinch",
    "pinch": "pinch",

    # Đơn vị đặc biệt
    "cans": "can",
    "can": "can",

    "packages": "package",
    "package": "package",

    "packets": "packet",
    "packet": "packet",

    "stalks": "stalk",
    "stalk": "stalk",

    "scoops": "scoop",
    "scoop": "scoop",

    "bunches": "bunch",
    "bunch": "bunch",

    "heads": "head",
    "head": "head"
}


COUNTABLE = {
    "egg", "eggs",
    "egg yolk", "egg yolks",
    "egg white", "egg whites",

    "onion", "onions",
    "red onion", "red onions",
    "white onion", "white onions",

    "tomato", "tomatoes",
    "potato", "potatoes",
    "carrot", "carrots",

    "lemon", "lemons",
    "lime", "limes",
    "banana", "bananas",
    "apple", "apples",

    "bay leaf", "bay leaves",
    "bell pepper", "bell peppers",
    "whole chicken"
}


REVIEW_UNITS = {
    "can",
    "package",
    "packet",
    "stalk",
    "scoop",
    "bunch",
    "head"
}


NUMBER_PATTERN = (
    r"\d+\s+\d+/\d+"
    r"|\d+/\d+"
    r"|\d+(?:\.\d+)?"
)


def normalize_fractions(text):

    for symbol, value in FRACTIONS.items():

        text = re.sub(
            rf"(?<=\d){symbol}",
            f" {value}",
            text
        )

        text = text.replace(symbol, value)

    return text.replace("⁄", "/")


def parse_number(text):

    return float(
        sum(
            Fraction(part)
            for part in text.strip().split()
        )
    )


def remove_size_modifier(text):

    return re.sub(
        r"^(?:(?:extra[- ]large|small|medium|large)\s+)+",
        "",
        text,
        flags=re.IGNORECASE
    ).strip()


def clean_name(name):

    name = re.sub(
        r"^\([^)]*\)\s*",
        "",
        name
    )

    name = re.sub(
        r"^of\s+",
        "",
        name,
        flags=re.IGNORECASE
    )

    name = name.split(",")[0].strip()

    name = re.sub(
        r"\s+(?:to taste|for frying|for deep-frying)$",
        "",
        name,
        flags=re.IGNORECASE
    )

    name = re.sub(
        r"\s*\(optional\)$",
        "",
        name,
        flags=re.IGNORECASE
    )

    name = remove_size_modifier(name)

    return name.strip(" ,.").casefold()


def parse_ingredient(raw):

    text = normalize_fractions(raw.strip())

    result = {
        "sourceText": raw,
        "nameEn": clean_name(text),
        "quantity": None,
        "unit": "unknown",
        "parseStatus": "unknown",
        "requiresReview": True,
        "optional": bool(
            re.search(r"\boptional\b", raw, re.IGNORECASE)
        )
    }

    # Định lượng gần đúng
    approximate = bool(
        re.match(
            r"^(?:about|approximately|approx\.?)\s+",
            text,
            re.IGNORECASE
        )
    )

    text = re.sub(
        r"^(?:about|approximately|approx\.?)\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    result["approximate"] = approximate

    match = re.match(
        rf"^({NUMBER_PATTERN})\s*(.*)$",
        text
    )

    if not match:
        return result

    quantity_text, remaining = match.groups()

    # Không tự chọn định lượng từ khoảng số lượng
    range_match = re.match(
        rf"^(?:[-–—]|to)\s*({NUMBER_PATTERN})\s*(.*)$",
        remaining,
        re.IGNORECASE
    )

    if range_match:

        try:
            result["quantityRange"] = [
                parse_number(quantity_text),
                parse_number(range_match.group(1))
            ]

        except (ValueError, ZeroDivisionError):
            pass

        return result

    try:

        quantity = parse_number(quantity_text)

    except (ValueError, ZeroDivisionError):

        return result

    if quantity <= 0:
        return result

    remaining = remove_size_modifier(remaining)

    # Tách đơn vị
    for unit in sorted(UNITS, key=len, reverse=True):

        unit_match = re.match(
            rf"^{re.escape(unit)}(?=\s|[.(,]|$)",
            remaining,
            re.IGNORECASE
        )

        if not unit_match:
            continue

        standard_unit = UNITS[unit]

        name = remaining[unit_match.end():].lstrip(". ")

        # Ví dụ: 1 can (21 ounces / 600 g) ...
        if standard_unit in REVIEW_UNITS and quantity == 1:

            metric_match = re.match(
                r"^\([^)]*?(\d+(?:\.\d+)?)\s*(kg|g|ml|l)\b[^)]*\)",
                name,
                re.IGNORECASE
            )

            if metric_match:

                quantity = float(metric_match.group(1))

                standard_unit = metric_match.group(2).lower()

                name = name[metric_match.end():]

        name = clean_name(name)

        if not name:
            return result

        # Quy đổi ounce khối lượng sang gram
        if standard_unit == "oz":

            quantity = round(
                quantity * 28.349523125,
                2
            )

            standard_unit = "g"

        result.update({
            "nameEn": name,
            "quantity": quantity,
            "unit": standard_unit,
            "parseStatus": "parsed",
            "requiresReview": (
                approximate
                or standard_unit in REVIEW_UNITS
                or result["optional"]
                or bool(
                    re.search(r"\bor\b", raw, re.IGNORECASE)
                )
            )
        })

        return result

    # Nguyên liệu tính theo số lượng
    name = clean_name(remaining)

    if name in COUNTABLE:

        result.update({
            "nameEn": name,
            "quantity": quantity,
            "unit": "piece",
            "parseStatus": "parsed",
            "requiresReview": approximate or result["optional"]
        })

    return result
