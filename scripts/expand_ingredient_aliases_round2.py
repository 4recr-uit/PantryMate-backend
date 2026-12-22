from scripts import expand_ingredient_aliases as exp


ROUND_2 = {

    # ====================================
    # PEPPER AND SPICES
    # ====================================

    "cayenne pepper": [
        "cayenne pepper",
        "ground cayenne pepper",
        "cayenne pepper powder",
        "ớt cayenne",
        "bột ớt cayenne"
    ],

    "pepper": [
        "pepper",
        "tiêu",
        "hạt tiêu"
    ],

    "smoked paprika": [
        "smoked paprika",
        "smoked paprika powder",
        "bột paprika hun khói"
    ],

    "ground coriander": [
        "ground coriander",
        "ground coriander seeds",
        "coriander powder",
        "bột hạt rau mùi"
    ],

    "coriander seeds": [
        "coriander seed",
        "coriander seeds",
        "hạt rau mùi",
        "hạt ngò"
    ],

    "coriander": [
        "coriander"
    ],

    "nutmeg": [
        "nutmeg",
        "nhục đậu khấu"
    ],

    "ground nutmeg": [
        "ground nutmeg",
        "nutmeg powder",
        "bột nhục đậu khấu"
    ],

    "ground ginger": [
        "ground ginger",
        "ginger powder",
        "powdered ginger",
        "bột gừng"
    ],

    "dried rosemary": [
        "dried rosemary",
        "dry rosemary",
        "hương thảo khô",
        "lá hương thảo khô"
    ],

    "fresh rosemary": [
        "fresh rosemary",
        "hương thảo tươi",
        "lá hương thảo tươi"
    ],

    "dried thyme": [
        "dried thyme",
        "dry thyme",
        "cỏ xạ hương khô"
    ],

    "bay leaf": [
        "bay leaf",
        "bay leaves",
        "dried bay leaves",
        "lá nguyệt quế",
        "lá nguyệt quế khô"
    ],

    "turmeric": [
        "turmeric",
        "nghệ"
    ],

    "ground turmeric": [
        "ground turmeric",
        "turmeric powder",
        "powdered turmeric",
        "bột nghệ"
    ],

    "ground cloves": [
        "ground cloves",
        "clove powder",
        "bột đinh hương"
    ],

    "cloves": [
        "cloves",
        "whole cloves",
        "đinh hương"
    ],

    "red pepper flakes": [
        "red pepper flakes",
        "crushed red pepper",
        "chili flakes",
        "chilli flakes",
        "ớt khô nghiền",
        "ớt vảy"
    ],

    "curry powder": [
        "curry powder",
        "bột cà ri"
    ],

    "garam masala": [
        "garam masala",
        "bột garam masala",
        "gia vị garam masala"
    ],

    "berbere spice blend": [
        "berbere",
        "berbere spice",
        "berbere spice blend",
        "gia vị berbere"
    ],

    # ====================================
    # SAUCES AND VINEGAR
    # ====================================

    "worcestershire sauce": [
        "worcestershire sauce",
        "worcester sauce",
        "sốt worcestershire",
        "xốt worcestershire"
    ],

    "dijon mustard": [
        "dijon mustard",
        "mù tạt dijon",
        "sốt mù tạt dijon"
    ],

    "mustard powder": [
        "mustard powder",
        "ground mustard",
        "dry mustard powder",
        "bột mù tạt"
    ],

    "vinegar": [
        "vinegar",
        "giấm",
        "dấm"
    ],

    "apple cider vinegar": [
        "apple cider vinegar",
        "cider vinegar",
        "giấm táo",
        "dấm táo"
    ],

    "white vinegar": [
        "white vinegar",
        "distilled white vinegar",
        "giấm trắng"
    ],

    "rice vinegar": [
        "rice vinegar",
        "rice wine vinegar",
        "giấm gạo"
    ],

    "chicken broth": [
        "chicken broth",
        "nước dùng gà",
        "nước luộc gà"
    ],

    "chicken stock": [
        "chicken stock",
        "nước hầm xương gà"
    ],

    "beef broth": [
        "beef broth",
        "nước dùng bò"
    ],

    "vegetable broth": [
        "vegetable broth",
        "nước dùng rau củ"
    ],

    # ====================================
    # OIL AND FAT
    # ====================================

    "oil": [
        "oil",
        "cooking oil",
        "dầu dùng để nấu ăn"
    ],

    "extra virgin olive oil": [
        "extra virgin olive oil",
        "extra-virgin olive oil",
        "evoo",
        "dầu ô liu nguyên chất extra virgin"
    ],

    "margarine": [
        "margarine",
        "bơ thực vật"
    ],

    "shortening": [
        "shortening",
        "vegetable shortening",
        "mỡ thực vật shortening"
    ],

    "ghee": [
        "ghee",
        "bơ ghee"
    ],

    # ====================================
    # WATER
    # ====================================

    "water": [
        "cold water",
        "warm water",
        "hot water",
        "lukewarm water",
        "boiling water",
        "nước lạnh",
        "nước ấm",
        "nước nóng",
        "nước sôi"
    ],

    # ====================================
    # DAIRY
    # ====================================

    "buttermilk": [
        "buttermilk",
        "sữa bơ buttermilk"
    ],

    "whipping cream": [
        "whipping cream",
        "kem tươi whipping cream"
    ],

    "evaporated milk": [
        "evaporated milk",
        "unsweetened evaporated milk",
        "sữa cô đặc không đường"
    ],

    # ====================================
    # SUGAR AND SWEETENERS
    # ====================================

    "caster sugar": [
        "caster sugar",
        "castor sugar",
        "superfine sugar",
        "đường hạt mịn"
    ],

    "dark brown sugar": [
        "dark brown sugar",
        "đường nâu đậm"
    ],

    "light brown sugar": [
        "light brown sugar",
        "đường nâu nhạt"
    ],

    "packed brown sugar": [
        "packed brown sugar",
        "đường nâu nén chặt"
    ],

    "molasses": [
        "molasses",
        "mật rỉ đường",
        "rỉ mật"
    ],

    # ====================================
    # BAKING
    # ====================================

    "vanilla": [
        "vanilla",
        "vani"
    ],

    "vanilla essence": [
        "vanilla essence",
        "hương vani"
    ],

    "cream of tartar": [
        "cream of tartar",
        "bột cream of tartar",
        "potassium bitartrate"
    ],

    "chocolate chips": [
        "chocolate chips",
        "chocolate morsels",
        "sô cô la chip",
        "socola chip"
    ],

    "self-raising flour": [
        "self-raising flour",
        "self raising flour",
        "self-rising flour",
        "self rising flour",
        "bột mì tự nở",
        "bột mì có sẵn chất tạo nở"
    ],

    "kosher salt": [
        "kosher salt",
        "muối kosher"
    ],

    # ====================================
    # DRIED FRUITS
    # ====================================

    "raisins": [
        "raisin",
        "raisins",
        "dried grapes",
        "nho khô"
    ],

    "dehydrated lemon peel": [
        "dehydrated lemon peel",
        "dried lemon peel",
        "vỏ chanh vàng khô"
    ],

    "lemon zest": [
        "lemon zest",
        "grated lemon zest",
        "vỏ chanh vàng bào"
    ],

    "lime zest": [
        "lime zest",
        "grated lime zest",
        "vỏ chanh xanh bào"
    ]
}


# Kết hợp với bộ từ điển mở rộng lần trước
for canonical, variants in ROUND_2.items():

    exp.NEW_ALIASES.setdefault(
        canonical,
        []
    ).extend(variants)


if __name__ == "__main__":

    exp.main()
