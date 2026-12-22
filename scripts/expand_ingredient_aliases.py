import json
import argparse
import shutil
import unicodedata

from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent.parent

ALIASES_FILE = (
    BASE_DIR / "data/processed/ingredient_aliases.json"
)


NEW_ALIASES = {

    # ====================================
    # TRỨNG VÀ SỮA
    # ====================================

    "eggs": [
        "chicken egg",
        "chicken eggs",
        "whole egg",
        "whole eggs",
        "large egg",
        "large eggs",
        "small egg",
        "medium eggs"
    ],

    "egg yolk": [
        "egg yolk",
        "egg yolks",
        "lòng đỏ trứng"
    ],

    "egg white": [
        "egg white",
        "egg whites",
        "lòng trắng trứng"
    ],

    "milk": [
        "fresh milk"
    ],

    "whole milk": [
        "whole milk",
        "full-fat milk",
        "sữa nguyên kem"
    ],

    "milk powder": [
        "milk powder",
        "powdered milk",
        "dry milk",
        "sữa bột"
    ],

    "condensed milk": [
        "condensed milk",
        "sweetened condensed milk",
        "sữa đặc",
        "sữa đặc có đường"
    ],

    "yogurt": [
        "yogurt",
        "yoghurt",
        "plain yogurt",
        "plain yoghurt",
        "sữa chua"
    ],

    "cream": [
        "cream",
        "kem sữa"
    ],

    "heavy cream": [
        "heavy cream",
        "heavy whipping cream",
        "kem sữa béo"
    ],

    "sour cream": [
        "sour cream",
        "kem chua"
    ],

    # ====================================
    # PHÔ MAI
    # ====================================

    "cheddar cheese": [
        "cheddar",
        "cheddar cheese",
        "grated cheddar",
        "grated cheddar cheese",
        "shredded cheddar",
        "shredded cheddar cheese",
        "sliced cheddar cheese",
        "phô mai cheddar"
    ],

    "mozzarella cheese": [
        "mozzarella",
        "mozzarella cheese",
        "grated mozzarella",
        "grated mozzarella cheese",
        "shredded mozzarella",
        "shredded mozzarella cheese",
        "phô mai mozzarella"
    ],

    "parmesan cheese": [
        "parmesan",
        "parmesan cheese",
        "grated parmesan",
        "grated parmesan cheese",
        "freshly grated parmesan",
        "freshly-grated parmesan",
        "freshly grated parmesan cheese",
        "phô mai parmesan"
    ],

    "cottage cheese": [
        "cottage cheese",
        "small curd cottage cheese",
        "phô mai cottage"
    ],

    "cream cheese": [
        "cream cheese",
        "phô mai kem"
    ],

    "ricotta": [
        "ricotta",
        "ricotta cheese",
        "phô mai ricotta"
    ],

    "feta cheese": [
        "feta",
        "feta cheese",
        "phô mai feta"
    ],

    # ====================================
    # MÌ VÀ NGŨ CỐC
    # ====================================

    "spaghetti": [
        "spaghetti",
        "mì spaghetti",
        "mi spaghetti",
        "mì spaghetti khô",
        "mì ống spaghetti",
        "dried spaghetti",
        "dry spaghetti",
        "uncooked spaghetti",
        "spaghetti pasta",
        "spaghetti noodles"
    ],

    "macaroni": [
        "macaroni",
        "elbow macaroni",
        "dry macaroni",
        "dried macaroni",
        "uncooked macaroni",
        "nui macaroni",
        "nui ống cong"
    ],

    "pasta": [
        "pasta",
        "dry pasta",
        "dried pasta",
        "uncooked pasta",
        "mì pasta"
    ],

    "penne": [
        "penne",
        "penne pasta",
        "dry penne",
        "dried penne",
        "mì penne"
    ],

    "lasagna sheets": [
        "lasagna sheets",
        "lasagne sheets",
        "lasagna noodles",
        "mì lá lasagna"
    ],

    "egg noodles": [
        "egg noodles",
        "dried egg noodles",
        "mì trứng"
    ],

    "rice noodles": [
        "rice noodles",
        "dried rice noodles",
        "dry rice noodles",
        "mì gạo"
    ],

    "rice": [
        "uncooked rice",
        "raw rice"
    ],

    "white rice": [
        "white rice",
        "uncooked white rice",
        "gạo trắng"
    ],

    "cooked rice": [
        "cooked rice",
        "leftover cooked rice",
        "cơm",
        "cơm nguội",
        "cơm trắng"
    ],

    "breadcrumbs": [
        "bread crumbs",
        "breadcrumbs",
        "dry breadcrumbs",
        "dried breadcrumbs",
        "vụn bánh mì",
        "bột bánh mì vụn"
    ],

    "panko": [
        "panko",
        "panko breadcrumbs",
        "panko bread crumbs",
        "bột chiên xù panko"
    ],

    "bread": [
        "bread",
        "bánh mì"
    ],

    "white bread": [
        "white bread",
        "white bread slices",
        "bánh mì trắng"
    ],

    "cornstarch": [
        "cornstarch",
        "corn starch",
        "bột bắp",
        "tinh bột ngô"
    ],

    "rice flour": [
        "rice flour",
        "bột gạo"
    ],

    "oats": [
        "oats",
        "yến mạch"
    ],

    "rolled oats": [
        "rolled oats",
        "old-fashioned oats",
        "yến mạch cán dẹt"
    ],

    # ====================================
    # RAU CỦ
    # ====================================

    "tomato": [
        "fresh tomatoes",
        "fresh tomato",
        "chopped fresh tomatoes",
        "fresh chopped tomatoes",
        "diced fresh tomatoes"
    ],

    "potato": [
        "peeled potato",
        "peeled potatoes",
        "raw potatoes",
        "diced potatoes",
        "sliced potatoes"
    ],

    "carrot": [
        "peeled carrots",
        "chopped carrots",
        "diced carrots",
        "sliced carrots",
        "grated carrots"
    ],

    "garlic": [
        "garlic clove",
        "garlic cloves",
        "clove of garlic",
        "cloves of garlic",
        "chopped garlic",
        "minced garlic",
        "crushed garlic",
        "fresh garlic",
        "tỏi băm",
        "tỏi đập dập",
        "tép tỏi"
    ],

    "onion": [
        "chopped onion",
        "chopped onions",
        "diced onion",
        "diced onions",
        "sliced onion",
        "sliced onions",
        "hành tây băm",
        "hành tây thái lát"
    ],

    "yellow onion": [
        "yellow onion",
        "yellow onions",
        "chopped yellow onion",
        "diced yellow onions",
        "hành tây vàng"
    ],

    "red onion": [
        "red onion",
        "red onions",
        "chopped red onion",
        "sliced red onion",
        "hành tây đỏ"
    ],

    "white onion": [
        "white onion",
        "white onions",
        "chopped white onion",
        "hành tây trắng"
    ],

    "green onion": [
        "chopped green onions",
        "chopped scallions",
        "sliced scallions",
        "hành lá cắt nhỏ"
    ],

    "spinach": [
        "fresh spinach",
        "spinach leaves",
        "chopped fresh spinach",
        "rau chân vịt"
    ],

    "mushroom": [
        "fresh mushrooms",
        "sliced mushrooms",
        "chopped mushrooms"
    ],

    "ginger": [
        "fresh ginger",
        "grated ginger",
        "chopped ginger",
        "minced ginger",
        "gừng tươi",
        "gừng băm"
    ],

    "cucumber": [
        "cucumbers",
        "sliced cucumber",
        "chopped cucumber"
    ],

    "cabbage": [
        "chopped cabbage",
        "shredded cabbage",
        "sliced cabbage"
    ],

    "bell pepper": [
        "bell pepper",
        "bell peppers",
        "sweet bell pepper",
        "ớt chuông"
    ],

    "red bell pepper": [
        "red bell pepper",
        "red bell peppers",
        "ớt chuông đỏ"
    ],

    "green bell pepper": [
        "green bell pepper",
        "green bell peppers",
        "ớt chuông xanh"
    ],

    "broccoli": [
        "broccoli",
        "broccoli florets",
        "bông cải xanh",
        "súp lơ xanh"
    ],

    "cauliflower": [
        "cauliflower",
        "cauliflower florets",
        "súp lơ trắng",
        "bông cải trắng"
    ],

    "lettuce": [
        "lettuce",
        "lettuce leaves",
        "xà lách",
        "rau xà lách"
    ],

    "celery": [
        "celery",
        "celery stalk",
        "celery stalks",
        "chopped celery",
        "cần tây"
    ],

    "eggplant": [
        "eggplant",
        "eggplants",
        "aubergine",
        "aubergines",
        "cà tím"
    ],

    "zucchini": [
        "zucchini",
        "courgette",
        "courgettes",
        "bí ngòi"
    ],

    "sweet potato": [
        "sweet potato",
        "sweet potatoes",
        "khoai lang"
    ],

    # ====================================
    # THỊT VÀ HẢI SẢN
    # ====================================

    "chicken breast": [
        "boneless skinless chicken breast",
        "boneless skinless chicken breasts",
        "skinless boneless chicken breast",
        "ức gà không da không xương"
    ],

    "ground chicken": [
        "ground chicken",
        "minced chicken",
        "thịt gà xay"
    ],

    "ground beef": [
        "beef mince",
        "minced beef",
        "thịt bò băm"
    ],

    "ground pork": [
        "pork mince",
        "minced pork",
        "thịt lợn xay",
        "thịt heo băm"
    ],

    "pork belly": [
        "pork belly",
        "thịt ba chỉ",
        "thịt ba rọi"
    ],

    "bacon": [
        "bacon",
        "bacon strips",
        "strips of bacon",
        "bacon slices",
        "thịt xông khói bacon"
    ],

    "ham": [
        "ham",
        "sliced ham",
        "giăm bông"
    ],

    "salmon": [
        "fresh salmon",
        "cá hồi tươi"
    ],

    "tuna": [
        "tuna",
        "fresh tuna",
        "cá ngừ",
        "cá ngừ tươi"
    ],

    "shrimp": [
        "shrimps",
        "fresh shrimp",
        "tôm tươi"
    ],

    "squid": [
        "squid",
        "fresh squid",
        "mực",
        "mực tươi"
    ],

    # ====================================
    # GIA VỊ VÀ NƯỚC SỐT
    # ====================================

    "black pepper": [
        "black peppercorns",
        "freshly ground black pepper",
        "ground black pepper",
        "hạt tiêu đen",
        "tiêu đen xay"
    ],

    "white pepper": [
        "white pepper",
        "ground white pepper",
        "tiêu trắng"
    ],

    "garlic powder": [
        "garlic powder",
        "bột tỏi"
    ],

    "onion powder": [
        "onion powder",
        "bột hành tây"
    ],

    "chili powder": [
        "chili powder",
        "chilli powder",
        "bột ớt"
    ],

    "paprika": [
        "paprika",
        "paprika powder",
        "bột ớt paprika"
    ],

    "cumin": [
        "cumin",
        "cumin seeds",
        "hạt thì là Ai Cập"
    ],

    "ground cumin": [
        "ground cumin",
        "cumin powder",
        "bột thì là Ai Cập"
    ],

    "cinnamon": [
        "cinnamon",
        "quế"
    ],

    "ground cinnamon": [
        "ground cinnamon",
        "cinnamon powder",
        "bột quế"
    ],

    "coriander leaves": [
        "coriander leaves",
        "fresh coriander leaves",
        "cilantro",
        "fresh cilantro",
        "ngò rí",
        "rau mùi"
    ],

    "parsley": [
        "parsley",
        "fresh parsley",
        "chopped fresh parsley",
        "mùi tây",
        "rau mùi tây"
    ],

    "basil": [
        "basil",
        "fresh basil",
        "basil leaves",
        "chopped fresh basil",
        "húng quế"
    ],

    "thyme": [
        "thyme",
        "cỏ xạ hương"
    ],

    "oregano": [
        "oregano",
        "dried oregano",
        "lá oregano"
    ],

    "mayonnaise": [
        "mayonnaise",
        "mayo",
        "sốt mayonnaise",
        "xốt mayonnaise"
    ],

    "ketchup": [
        "ketchup",
        "tomato ketchup",
        "tương cà"
    ],

    "tomato paste": [
        "tomato paste",
        "cà chua cô đặc"
    ],

    "tomato sauce": [
        "tomato sauce",
        "sốt cà chua",
        "xốt cà chua"
    ],

    "spaghetti sauce": [
        "spaghetti sauce",
        "sốt mì spaghetti"
    ],

    "oyster sauce": [
        "oyster sauce",
        "dầu hào"
    ],

    "soy sauce": [
        "nước tương",
        "xì dầu"
    ],

    # ====================================
    # DẦU, BƠ VÀ CHẤT BÉO
    # ====================================

    "olive oil": [
        "dầu olive",
        "dầu oliu"
    ],

    "sesame oil": [
        "sesame oil",
        "dầu mè",
        "dầu vừng"
    ],

    "coconut oil": [
        "coconut oil",
        "dầu dừa"
    ],

    "sunflower oil": [
        "sunflower oil",
        "dầu hướng dương"
    ],

    "peanut oil": [
        "peanut oil",
        "groundnut oil",
        "dầu đậu phộng",
        "dầu lạc"
    ],

    "unsalted butter": [
        "unsalted butter",
        "bơ lạt",
        "bơ không muối"
    ],

    "salted butter": [
        "salted butter",
        "bơ mặn",
        "bơ có muối"
    ],

    # ====================================
    # CÁC LOẠI ĐẬU VÀ HẠT
    # ====================================

    "peanuts": [
        "peanut",
        "peanuts",
        "groundnuts",
        "đậu phộng",
        "lạc",
        "hạt lạc"
    ],

    "peanut butter": [
        "peanut butter",
        "bơ đậu phộng",
        "bơ lạc"
    ],

    "almonds": [
        "almond",
        "almonds",
        "hạnh nhân",
        "hạt hạnh nhân"
    ],

    "cashews": [
        "cashew",
        "cashews",
        "cashew nuts",
        "hạt điều"
    ],

    "walnuts": [
        "walnut",
        "walnuts",
        "hạt óc chó"
    ],

    "sesame seeds": [
        "sesame seed",
        "sesame seeds",
        "hạt mè",
        "hạt vừng",
        "mè",
        "vừng"
    ],

    "chickpeas": [
        "chickpea",
        "chickpeas",
        "garbanzo beans",
        "đậu gà"
    ],

    "lentils": [
        "lentil",
        "lentils",
        "đậu lăng"
    ],

    "mung beans": [
        "mung bean",
        "mung beans",
        "đậu xanh"
    ],

    # ====================================
    # TRÁI CÂY
    # ====================================

    "avocado": [
        "avocado",
        "avocados",
        "quả bơ",
        "trái bơ"
    ],

    "orange": [
        "orange",
        "oranges",
        "quả cam",
        "trái cam"
    ],

    "pineapple": [
        "pineapple",
        "dứa",
        "thơm",
        "khóm"
    ],

    "strawberry": [
        "strawberry",
        "strawberries",
        "dâu tây"
    ],

    "mango": [
        "mango",
        "mangoes",
        "xoài"
    ],

    "coconut": [
        "coconut",
        "coconuts",
        "quả dừa",
        "trái dừa"
    ],

    "lemon juice": [
        "lemon juice",
        "nước cốt chanh vàng"
    ],

    "lime juice": [
        "lime juice",
        "nước cốt chanh xanh"
    ],

    # ====================================
    # NGUYÊN LIỆU LÀM BÁNH
    # ====================================

    "baking soda": [
        "baking soda",
        "bicarbonate of soda",
        "sodium bicarbonate",
        "muối nở"
    ],

    "yeast": [
        "yeast",
        "men nở"
    ],

    "instant yeast": [
        "instant yeast",
        "men nở tức thì"
    ],

    "active dry yeast": [
        "active dry yeast",
        "men khô hoạt tính"
    ],

    "vanilla extract": [
        "vanilla extract",
        "chiết xuất vani",
        "tinh chất vani"
    ],

    "cocoa powder": [
        "cocoa powder",
        "bột ca cao",
        "bột cacao"
    ],

    "powdered sugar": [
        "powdered sugar",
        "icing sugar",
        "confectioners sugar",
        "confectioners' sugar",
        "đường bột"
    ],

    "brown sugar": [
        "brown sugar",
        "đường nâu"
    ],

    "honey": [
        "honey",
        "mật ong"
    ],

    "puff pastry": [
        "puff pastry",
        "puff pastry sheet",
        "puff pastry sheets",
        "bột ngàn lớp"
    ]
}


# ====================================
# NORMALIZE ALIAS KEY
# ====================================

def normalize_key(value):

    value = unicodedata.normalize(
        "NFKC",
        value
    )

    return " ".join(
        value.strip().casefold().split()
    )


# ====================================
# MAIN
# ====================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--apply",
        action="store_true"
    )

    args = parser.parse_args()

    with ALIASES_FILE.open(encoding="utf-8") as f:

        aliases = json.load(f)

    original_count = len(aliases)

    original_alias_count = sum(
        len(values)
        for values in aliases.values()
    )

    # Lưu tên chuẩn hóa của mỗi alias
    owners = {}

    for canonical, variants in aliases.items():

        for variant in [canonical] + variants:

            key = normalize_key(variant)

            owners.setdefault(
                key,
                canonical
            )

    conflicts = []

    added_aliases = 0

    new_groups = 0

    for canonical, variants in NEW_ALIASES.items():

        existing_owner = owners.get(
            normalize_key(canonical)
        )

        if (
            existing_owner
            and existing_owner != canonical
        ):

            conflicts.append({
                "alias": canonical,
                "existing": existing_owner,
                "requested": canonical
            })

            continue

        if canonical not in aliases:

            aliases[canonical] = []

            new_groups += 1

        existing_keys = {
            normalize_key(value)
            for value in aliases[canonical]
        }

        for variant in [canonical] + variants:

            key = normalize_key(variant)

            owner = owners.get(key)

            # Không tự ghi đè alias thuộc nhóm khác
            if owner and owner != canonical:

                conflicts.append({
                    "alias": variant,
                    "existing": owner,
                    "requested": canonical
                })

                continue

            if key in existing_keys:
                continue

            aliases[canonical].append(variant)

            existing_keys.add(key)

            owners[key] = canonical

            added_aliases += 1

    print("========== ALIAS EXPANSION ==========")

    print("Original canonical names:", original_count)

    print("New canonical groups:", new_groups)

    print("Added aliases:", added_aliases)

    print("Final canonical names:", len(aliases))

    print("Original aliases:", original_alias_count)

    print(
        "Final aliases:",
        sum(len(v) for v in aliases.values())
    )

    print("Conflicts:", len(conflicts))

    for conflict in conflicts:

        print("Skipped conflicting alias:", conflict)

    if not args.apply:

        print("\nPreview mode: no files changed.")

        print("Run with --apply to save.")

        return

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    backup = ALIASES_FILE.with_name(
        f"ingredient_aliases.backup_{timestamp}.json"
    )

    shutil.copy2(
        ALIASES_FILE,
        backup
    )

    temp = ALIASES_FILE.with_suffix(".tmp")

    with temp.open("w", encoding="utf-8") as f:

        json.dump(
            aliases,
            f,
            ensure_ascii=False,
            indent=2
        )

    temp.replace(ALIASES_FILE)

    print("\nBackup:", backup)

    print("Output:", ALIASES_FILE)


if __name__ == "__main__":

    main()
