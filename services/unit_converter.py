UNIT_MAP = {
    # Khối lượng
    "g": ("mass", 1, "g"),
    "gram": ("mass", 1, "g"),
    "kg": ("mass", 1000, "g"),
    "mg": ("mass", 0.001, "g"),
    "lb": ("mass", 453.59237, "g"),

    # Thể tích
    "ml": ("volume", 1, "ml"),
    "l": ("volume", 1000, "ml"),
    "lít": ("volume", 1000, "ml"),
    "liter": ("volume", 1000, "ml"),
    "cup": ("volume", 240, "ml"),
    "cups": ("volume", 240, "ml"),
    "tsp": ("volume", 5, "ml"),
    "teaspoon": ("volume", 5, "ml"),
    "tbsp": ("volume", 15, "ml"),
    "tablespoon": ("volume", 15, "ml"),

    # Số lượng
    "piece": ("count", 1, "piece"),
    "pieces": ("count", 1, "piece"),
    "quả": ("count", 1, "piece"),
    "cái": ("count", 1, "piece"),

    # Đơn vị đặc biệt
    "clove": ("clove", 1, "clove"),
    "slice": ("slice", 1, "slice"),
    "pinch": ("pinch", 1, "pinch")
}


def normalize_quantity(quantity, unit):

    if quantity is None:
        return None

    unit = unit.strip().casefold()

    if unit not in UNIT_MAP:
        return None

    dimension, factor, standard_unit = UNIT_MAP[unit]

    return {
        "quantity": round(quantity * factor, 4),
        "unit": standard_unit,
        "dimension": dimension
    }


def compare_quantity(
    required_quantity,
    required_unit,
    available_quantity,
    available_unit
):

    required = normalize_quantity(
        required_quantity,
        required_unit
    )

    available = normalize_quantity(
        available_quantity,
        available_unit
    )

    if required is None or available is None:

        return {
            "status": "unknown",
            "missingQuantity": None
        }

    if required["dimension"] != available["dimension"]:

        return {
            "status": "incompatible_unit",
            "missingQuantity": None
        }

    missing = max(
        0,
        required["quantity"] - available["quantity"]
    )

    return {
        "status": "sufficient" if missing == 0 else "insufficient",
        "requiredQuantity": required["quantity"],
        "availableQuantity": available["quantity"],
        "missingQuantity": round(missing, 4),
        "unit": required["unit"]
    }
