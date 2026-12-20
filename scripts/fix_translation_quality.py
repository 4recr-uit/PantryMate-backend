import json
import argparse
import re
from pathlib import Path
from datetime import datetime
from collections import Counter


BASE_DIR = Path(__file__).resolve().parent.parent

CATALOG_FILE = (
    BASE_DIR / "data/processed/recipes_catalog.json"
)

CACHE_FILE = (
    BASE_DIR / "data/processed/recipe_translations_vi.json"
)

REPORT_FILE = (
    BASE_DIR / "data/processed/translation_quality_report.json"
)


# ==========================================
# 1. INGREDIENT TRANSLATION DICTIONARY
# ==========================================

GLOSSARY = {
    "egg": "trứng",
    "eggs": "trứng",
    "chicken": "thịt gà",
    "pork": "thịt heo",
    "beef": "thịt bò",
    "milk": "sữa",
    "wheat flour": "bột mì",
    "all-purpose flour": "bột mì đa dụng",
    "sugar": "đường",
    "salt": "muối",
    "water": "nước",
    "butter": "bơ",
    "margarine": "bơ thực vật",
    "butter or margarine": "bơ hoặc bơ thực vật",

    "garlic": "tỏi",
    "onion": "hành tây",
    "yellow onion": "hành tây vàng",
    "ginger": "gừng",
    "tomato": "cà chua",
    "tomatoes": "cà chua",
    "potato": "khoai tây",
    "potatoes": "khoai tây",

    "carrot": "cà rốt",
    "celery": "cần tây",
    "cucumber": "dưa leo",
    "bitter melon": "khổ qua",
    "okra": "đậu bắp",
    "fresh okra": "đậu bắp tươi",
    "lettuce": "xà lách",
    "avocado": "quả bơ",
    "mushroom": "nấm",

    "vinegar": "giấm",
    "soy sauce": "nước tương",
    "fish sauce": "nước mắm",
    "oyster sauce": "dầu hào",

    "vegetable oil": "dầu thực vật",
    "olive oil": "dầu ô liu",
    "coconut oil": "dầu dừa",
    "palm oil": "dầu cọ",
    "canola oil": "dầu cải",
    "coconut milk": "nước cốt dừa",

    "black pepper": "tiêu đen",
    "white pepper": "tiêu trắng",
    "pepper": "tiêu",
    "paprika": "bột ớt paprika",
    "turmeric": "nghệ",
    "cinnamon": "quế",

    "cumin": "thì là Ai Cập",
    "cumin seeds": "hạt thì là Ai Cập",
    "mustard seeds": "hạt mù tạt",
    "dry mustard": "bột mù tạt",
    "fennel seeds": "hạt tiểu hồi",
    "fenugreek leaves": "lá cỏ cà ri",

    "coriander": "rau mùi (coriander)",
    "ground coriander": "bột hạt mùi",
    "cilantro": "rau mùi",
    "parsley": "mùi tây",
    "rosemary": "hương thảo",
    "thyme": "cỏ xạ hương",
    "oregano": "lá oregano",
    "mint": "bạc hà",
    "bay leaf": "lá nguyệt quế",
    "bay leaves": "lá nguyệt quế",
    "lemongrass": "sả",
    "galangal": "riềng",

    "garlic paste": "tỏi nghiền",
    "ginger paste": "gừng nghiền",
    "chili powder": "bột ớt",
    "chile powder": "bột ớt",
    "red chile powder": "bột ớt đỏ",
    "cayenne pepper": "ớt cayenne",
    "ground cayenne pepper": "bột ớt cayenne",
    "curry powder": "bột cà ri",

    "baking powder": "bột nở",
    "baking soda": "muối nở",
    "yeast": "men nở",
    "cornstarch": "tinh bột ngô",
    "icing sugar": "đường bột",
    "powdered sugar": "đường bột",

    "lemon juice": "nước cốt chanh vàng",
    "lime juice": "nước cốt chanh xanh",
    "fresh lemon juice": "nước cốt chanh vàng tươi",

    "chicken fat": "mỡ gà",
    "chicken gizzards": "mề gà",
    "chicken livers": "gan gà",
    "chicken stock": "nước dùng gà",
    "chicken broth": "nước dùng gà",
    "pork stock": "nước dùng heo",
    "pork broth": "nước dùng heo",

    "kidney beans": "đậu thận",
    "frozen peas": "đậu Hà Lan đông lạnh",
    "frozen corn": "ngô đông lạnh",
    "cooked rice": "cơm đã nấu chín",

    "raisins": "nho khô",
    "shredded coconut": "dừa nạo",
    "cheddar cheese": "phô mai cheddar",
    "corn tortilla chips": "bánh tortilla ngô giòn",
    "thousand island dressing": "sốt Thousand Island",
    "coconut yogurt": "sữa chua dừa",
}


# ==========================================
# 2. RECIPE NAME CORRECTIONS
# ==========================================

NAME_FIXES = {
    "recipe_1854": (
        "Lemon Impossible Pie",
        "Bánh pie chanh"
    ),
    "recipe_1721": (
        "Kaiserschmarrn (Austrian Shredded Pancake)",
        "Kaiserschmarrn (Bánh kếp xé kiểu Áo)"
    ),
    "recipe_1731": (
        "Kanya (Liberian Okra Soup)",
        "Kanya (Canh đậu bắp kiểu Liberia)"
    ),
    "recipe_2671": (
        "Pork Pot Pie",
        "Bánh nướng nhân thịt heo"
    ),
    "recipe_0336": (
        "Binagoongan (Sautéed Pork with Shrimp Paste)",
        "Binagoongan (Thịt heo xào mắm tôm Philippines)"
    ),
    "recipe_1000": (
        "Dirty Rice",
        "Cơm trộn kiểu Louisiana (Dirty Rice)"
    ),
    "recipe_0634": (
        "Chicken Curry",
        "Cà ri gà"
    ),
    "recipe_3434": (
        "Taco Salad",
        "Salad kiểu taco"
    ),
    "recipe_3544": (
        "Tom Kha Kai",
        "Tom Kha Kai (Canh gà riềng nước cốt dừa)"
    ),
    "recipe_0171": (
        "Baby Back Ribs",
        "Sườn non heo"
    ),
    "recipe_0173": (
        "Backyard Barbecue Ribs",
        "Sườn heo nướng BBQ"
    ),
    "recipe_0178": (
        "Bacon-Wrapped Scallops",
        "Sò điệp cuộn thịt xông khói"
    ),
    "recipe_0182": (
        "Baked Beans",
        "Đậu hầm nướng"
    ),
    "recipe_0158": (
        "Austrian Napkin Dumpling (Serviettenknödel)",
        "Bánh mì viên kiểu Áo (Serviettenknödel)"
    ),
    "recipe_0166": (
        "Ayib (Ethiopian Fresh Cheese)",
        "Phô mai tươi Ethiopia (Ayib)"
    ),
}


# ==========================================
# 3. SPECIAL INGREDIENT CORRECTIONS
# ==========================================

# Index bắt đầu từ 0.

INGREDIENT_FIXES = {
    "recipe_0336": {
        7: "mắm tôm Philippines (bagoong alamang)",
    },
    "recipe_0634": {
        15: "nước cốt nửa quả chanh vàng",
    },
    "recipe_1000": {
        8: "hành tây vàng",
        12: "ớt chuông xanh",
        14: "tỏi",
        16: "sốt Tabasco",
    },
    "recipe_1731": {
        3: "thịt gà hoặc cá",
        4: "nước dùng gà hoặc nước",
    },
    "recipe_2671": {
        0: "vỏ bánh pie Pillsbury",
        1: "bơ thực vật hoặc bơ",
    },
    "recipe_3434": {
        0: "thịt gà không xương",
        9: "sốt picante (hoặc theo khẩu vị)",
        10: "quả bơ",
    },
    "recipe_3544": {
        3: "riềng",
        4: "ớt hiểm Thái",
    },
    "recipe_1649": {
        6: "hạt mùi",
        9: "thịt thăn heo hoặc sườn cốt lết",
    },
}


# ==========================================
# 4. COOKING STEP CORRECTIONS
# ==========================================

STEP_FIXES = {

    # Binagoongan
    "recipe_0336": {
        1: (
            "Khi thịt heo đã vàng, thêm tỏi, "
            "hành tây và cà chua vào xào."
        ),
        3: (
            "Thêm các nguyên liệu còn lại, "
            "đun nhỏ lửa đến khi thịt mềm. "
            "Có thể đun cho nước sốt sánh lại."
        ),
    },

    # Chicken Curry
    "recipe_0634": {
        0: (
            "Làm sạch và cắt thịt gà thành miếng nhỏ. "
            "Trộn với các nguyên liệu ướp và để 30 phút."
        ),
        1: (
            "Phi hạt thì là Ai Cập, hạt tiểu hồi "
            "và hạt mù tạt trong chảo lớn ở lửa vừa."
        ),
        2: "Thêm tỏi và gừng nghiền vào phi.",
        5: (
            "Áp chảo thịt gà theo từng mẻ "
            "trong một chảo riêng rồi cho ra bát."
        ),
        6: (
            "Khi hành tây vàng, thêm thịt gà đã ướp."
        ),
        7: (
            "Thêm bột cà ri và sữa chua dừa. "
            "Giảm lửa và nấu trong 35–40 phút."
        ),
        8: (
            "Thái nhỏ rau mùi tươi và thêm "
            "một ít nước cốt chanh vào cà ri."
        ),
        9: "Dùng kèm cơm hoặc bánh naan.",
    },

    # Dirty Rice
    "recipe_1000": {
        0: (
            "Băm nhỏ hành tây, ớt chuông, "
            "cần tây và tỏi."
        ),
        1: "Xay hoặc băm nhuyễn gan và mề gà.",
        2: (
            "Cho mỡ gà, mề gà, thịt heo và lá "
            "nguyệt quế vào chảo dày. Đun lửa lớn "
            "khoảng 6 phút đến khi thịt vàng đều, "
            "thỉnh thoảng đảo."
        ),
        3: (
            "Thêm hành tây, cần tây, ớt chuông, "
            "tỏi, sốt Tabasco, muối, tiêu, paprika, "
            "bột mù tạt, thì là Ai Cập, cỏ xạ hương "
            "và oregano. Đảo đều và vét kỹ đáy chảo."
        ),
        9: (
            "Nhấc chảo khỏi bếp, đậy nắp khoảng "
            "10 phút cho cơm mềm."
        ),
        10: "Bỏ lá nguyệt quế và dùng ngay.",
    },

    # Kaiserschmarrn
    "recipe_1721": {
        5: "Đun chảy bơ trong chảo rồi đổ bột vào.",
        7: (
            "Dùng thìa gỗ hoặc xẻng chia bánh "
            "thành bốn phần rồi lật. Sau đó "
            "xé bánh thành các miếng nhỏ."
        ),
        8: "Tiếp tục lật các miếng bánh đến khi chín.",
        9: "Rắc đường bột lên bánh trước khi dùng.",
    },

    # Lemon Impossible Pie
    "recipe_1854": {
        0: "Làm nóng lò trước ở 190°C (375°F).",
    },

    # Kanya
    "recipe_1731": {
        0: "Đun nóng dầu cọ trong nồi lớn ở lửa vừa.",
        2: (
            "Thêm thịt gà hoặc cá và nấu "
            "đến khi vàng đều các mặt."
        ),
        3: (
            "Đổ nước dùng gà hoặc cá vào, "
            "đun đến khi sôi liu riu."
        ),
        4: "Thêm đậu bắp thái lát và khuấy đều.",
        5: (
            "Nấu nhỏ lửa khoảng 20 phút "
            "đến khi đậu bắp mềm và chín."
        ),
        6: (
            "Thêm tôm càng xay, tiêu xay và muối "
            "theo khẩu vị."
        ),
        8: (
            "Nhấc nồi khỏi bếp và để nghỉ "
            "vài phút trước khi dùng."
        ),
    },

    # Pork Pot Pie
    "recipe_2671": {
        0: "Làm nóng lò trước ở 425°F.",
        2: (
            "Đun chảy bơ thực vật trong "
            "nồi ở lửa vừa."
        ),
        3: (
            "Thêm hành tây, nấu khoảng "
            "2 phút hoặc đến khi mềm."
        ),
        5: (
            "Từ từ thêm nước dùng và sữa. "
            "Khuấy liên tục đến khi hỗn hợp "
            "sủi bọt và đặc lại."
        ),
        6: (
            "Thêm thịt heo, ngô và đậu Hà Lan. "
            "Nhấc nồi khỏi bếp."
        ),
        8: (
            "Phủ lớp vỏ bánh thứ hai, "
            "bóp tạo viền và rạch ba khe trên mặt bánh."
        ),
    },

    # Taco Salad
    "recipe_3434": {
        0: "Lọc xương và cắt thịt gà thành khối nhỏ.",
        1: (
            "Đun nóng một ít dầu thực vật "
            "trong chảo lớn đến khi bắt đầu bốc khói."
        ),
        3: (
            "Thêm đậu thận đã để ráo nước, "
            "muối và bột ớt vào thịt gà."
        ),
        5: "Thái nhỏ cà chua, hành tây và xà lách.",
        6: "Bào nhỏ phô mai.",
        8: "Thái lát quả bơ rồi thêm vào salad.",
        9: "Bẻ bánh tortilla ngô thành miếng nhỏ.",
        11: (
            "Trang trí bằng bánh tortilla giòn, "
            "các lát bơ và cà chua."
        ),
    },

    # Tom Kha Kai
    "recipe_3544": {
        0: "Đun sôi nước dùng và nước cốt dừa.",
        1: "Thêm sả, riềng, ớt, đường và tiêu.",
        2: (
            "Thêm hành tây, cà chua, "
            "thịt gà cắt miếng và nấm."
        ),
        4: "Nhấc nồi khỏi bếp.",
        5: "Khuấy thêm nước cốt chanh và nước tương.",
        6: "Trang trí bằng rau mùi và ớt.",
    },

    # Inyama y'Isugi
    "recipe_1649": {
        0: "Làm nóng vỉ nướng ở mức nhiệt vừa đến cao.",
        1: (
            "Trộn dầu thực vật, tỏi băm, gừng bào, "
            "paprika, ớt cayenne, thì là Ai Cập, "
            "hạt mùi, muối và tiêu đen thành hỗn hợp."
        ),
        2: (
            "Thoa đều hỗn hợp gia vị lên thịt "
            "thăn heo hoặc sườn cốt lết."
        ),
        4: (
            "Trong khi nướng, dùng cọ phết "
            "phần gia vị còn lại lên thịt."
        ),
        5: (
            "Lấy thịt khỏi vỉ nướng và để nghỉ "
            "vài phút trước khi thái."
        ),
    },
}


# ==========================================
# 5. VALIDATION
# ==========================================

def normalize(text):

    return re.sub(
        r"\s+",
        " ",
        text.strip().casefold()
    )


def valid_translation(recipe, cached):

    if not isinstance(cached, dict):
        return False

    if not isinstance(cached.get("nameVi"), str):
        return False

    if not cached["nameVi"].strip():
        return False

    ingredients = cached.get("ingredientsVi")
    steps = cached.get("stepsVi")

    if not isinstance(ingredients, list):
        return False

    if not isinstance(steps, list):
        return False

    return (
        len(ingredients) == len(recipe["ingredients"])
        and len(steps) == len(recipe.get("stepsEn", []))
        and all(
            isinstance(value, str) and value.strip()
            for value in ingredients + steps
        )
    )


# ==========================================
# 6. MAIN
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--apply",
        action="store_true"
    )

    args = parser.parse_args()

    with open(CATALOG_FILE, encoding="utf-8") as f:
        catalog = json.load(f)

    with open(CACHE_FILE, encoding="utf-8") as f:
        translations = json.load(f)

    stats = Counter()

    changes = []
    invalid = []
    missing = []
    changed_recipes = set()

    def update(
        recipe_id,
        cached,
        field,
        new_value,
        source,
        index=None
    ):

        if index is None:
            old_value = cached[field]
        else:
            old_value = cached[field][index]

        if old_value == new_value:
            return

        changes.append({
            "recipeId": recipe_id,
            "field": field,
            "index": index,
            "source": source,
            "before": old_value,
            "after": new_value
        })

        if index is None:
            cached[field] = new_value
        else:
            cached[field][index] = new_value

        cached["reviewed"] = False

        stats[field] += 1
        changed_recipes.add(recipe_id)

    for recipe in catalog:

        recipe_id = recipe["id"]

        if recipe.get("language") != "en":
            continue

        if recipe_id not in translations:
            missing.append(recipe_id)
            continue

        cached = translations[recipe_id]

        if not valid_translation(recipe, cached):
            invalid.append(recipe_id)
            continue

        # ----------------------------------
        # Fix recipe name
        # ----------------------------------

        if recipe_id in NAME_FIXES:

            expected_name, new_name = (
                NAME_FIXES[recipe_id]
            )

            if recipe["nameEn"] == expected_name:

                update(
                    recipe_id,
                    cached,
                    "nameVi",
                    new_name,
                    expected_name
                )

        # ----------------------------------
        # Fix ingredients
        # ----------------------------------

        for index, ingredient in enumerate(
            recipe["ingredients"]
        ):

            source_name = ingredient["nameEn"]

            special = INGREDIENT_FIXES.get(
                recipe_id,
                {}
            )

            # Công thức cụ thể được ưu tiên.
            if index in special:

                new_name = special[index]

            else:

                new_name = GLOSSARY.get(
                    normalize(source_name)
                )

            if new_name is None:
                continue

            update(
                recipe_id,
                cached,
                "ingredientsVi",
                new_name,
                source_name,
                index
            )

        # ----------------------------------
        # Fix verified cooking steps
        # ----------------------------------

        for index, new_step in STEP_FIXES.get(
            recipe_id,
            {}
        ).items():

            if index >= len(recipe["stepsEn"]):
                continue

            update(
                recipe_id,
                cached,
                "stepsVi",
                new_step,
                recipe["stepsEn"][index],
                index
            )

        if not valid_translation(recipe, cached):

            raise ValueError(
                f"Invalid translation after fix: {recipe_id}"
            )

    report = {
        "applied": args.apply,
        "catalogSize": len(catalog),
        "cachedTranslations": len(translations),
        "changedRecipes": len(changed_recipes),
        "nameCorrections": stats["nameVi"],
        "ingredientCorrections": stats["ingredientsVi"],
        "stepCorrections": stats["stepsVi"],
        "invalidRecipes": invalid,
        "missingRecipes": missing,
        "changes": changes
    }

    # Chế độ mặc định chỉ tạo báo cáo.
    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=2
        )

    if args.apply and changes:

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        backup_file = CACHE_FILE.with_name(
            f"recipe_translations_vi."
            f"{timestamp}.backup.json"
        )

        backup_file.write_bytes(
            CACHE_FILE.read_bytes()
        )

        temporary = CACHE_FILE.with_suffix(
            ".quality.tmp"
        )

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

        print("Backup:", backup_file)
        print("Cache updated successfully.")

    else:
        print("No changes applied to translation cache.")

    print("\n========== TRANSLATION QUALITY ==========")
    print("Catalog size:", len(catalog))
    print("Cached translations:", len(translations))
    print("Changed recipes:", len(changed_recipes))
    print("Name corrections:", stats["nameVi"])
    print("Ingredient corrections:", stats["ingredientsVi"])
    print("Step corrections:", stats["stepsVi"])
    print("Invalid translations:", len(invalid))
    print("Missing translations:", len(missing))
    print("Report:", REPORT_FILE)


if __name__ == "__main__":
    main()
