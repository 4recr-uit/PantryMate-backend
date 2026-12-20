import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data/processed"

CATALOG_FILE = DATA_DIR / "recipes_catalog.json"
CACHE_FILE = DATA_DIR / "recipe_translations_vi.json"

DICTIONARY_FILE = DATA_DIR / "ingredient_translations_vi.json"

REPORT_FILE = DATA_DIR / "ingredient_translation_fix_report.json"


# =========================================
# INGREDIENT TRANSLATION DICTIONARY
# =========================================

TERMS = """
salt|muối
sea salt|muối biển
table salt|muối ăn
kosher salt|muối kosher
sugar|đường
brown sugar|đường nâu
dark brown sugar|đường nâu đậm
light brown sugar|đường nâu nhạt
packed brown sugar|đường nâu nén chặt
granulated white sugar|đường cát trắng
caster sugar|đường hạt mịn
superfine sugar|đường hạt siêu mịn
icing sugar|đường bột
powdered sugar|đường bột
vanilla sugar|đường vani
honey|mật ong
molasses|mật rỉ đường
golden syrup|siro đường vàng
maple syrup|siro lá phong
corn syrup|siro ngô
light corn syrup|siro ngô màu nhạt

egg|trứng
eggs|trứng
egg yolk|lòng đỏ trứng
egg yolks|lòng đỏ trứng
egg white|lòng trắng trứng
egg whites|lòng trắng trứng

milk|sữa
whole milk|sữa nguyên kem
soy milk|sữa đậu nành
evaporated milk|sữa cô đặc không đường
sweetened condensed milk|sữa đặc có đường
condensed milk|sữa đặc
buttermilk|sữa bơ (buttermilk)
cream|kem sữa
heavy cream|kem sữa béo
whipping cream|kem sữa dùng để đánh bông
heavy whipping cream|kem sữa béo dùng để đánh bông
whipped cream|kem đã đánh bông
sour cream|kem chua
yogurt|sữa chua
plain yogurt|sữa chua nguyên vị
coconut yogurt|sữa chua dừa
vanilla ice cream|kem vani

butter|bơ
unsalted butter|bơ lạt
salted butter|bơ mặn
margarine|bơ thực vật
butter or margarine|bơ hoặc bơ thực vật
margarine or butter|bơ thực vật hoặc bơ
ghee|bơ tinh lọc (ghee)
shortening|chất béo shortening
vegetable shortening|chất béo thực vật shortening

cream cheese|phô mai kem
ricotta cheese|phô mai ricotta
mascarpone cheese|phô mai mascarpone
parmesan cheese|phô mai Parmesan
grated parmesan cheese|phô mai Parmesan bào
cheddar cheese|phô mai cheddar
grated cheddar cheese|phô mai cheddar bào
shredded cheddar cheese|phô mai cheddar bào sợi
mozzarella cheese|phô mai mozzarella
grated mozzarella cheese|phô mai mozzarella bào
shredded mozzarella cheese|phô mai mozzarella bào sợi

wheat flour|bột mì
all-purpose flour|bột mì đa dụng
all-purpose bleached flour|bột mì đa dụng đã tẩy trắng
whole wheat flour|bột mì nguyên cám
white flour|bột mì trắng
bread flour|bột mì làm bánh mì
cake flour|bột mì làm bánh ngọt
self-raising flour|bột mì tự nở
self-rising flour|bột mì tự nở
cornstarch|tinh bột ngô
cornmeal|bột ngô xay
rice flour|bột gạo
semolina|bột lúa mì cứng semolina
rolled oats|yến mạch cán dẹt
oatmeal|yến mạch
bread crumbs|vụn bánh mì
breadcrumbs|vụn bánh mì
cornbread|bánh mì ngô

baking powder|bột nở
baking soda|muối nở
bicarbonate of soda|muối nở
yeast|men nở
active dry yeast|men nở khô hoạt tính
instant yeast|men nở nhanh
cream of tartar|bột cream of tartar

vanilla|vani
vanilla extract|chiết xuất vani
pure vanilla extract|chiết xuất vani nguyên chất
vanilla essence|hương liệu vani
almond extract|chiết xuất hạnh nhân
cocoa|ca cao
cocoa powder|bột ca cao
unsweetened cocoa powder|bột ca cao không đường
chocolate chips|hạt chocolate
semisweet chocolate chips|hạt chocolate bán ngọt
semisweet chocolate|chocolate bán ngọt
dark chocolate|chocolate đen

oil|dầu
cooking oil|dầu ăn
vegetable oil|dầu thực vật
canola oil|dầu cải
olive oil|dầu ô liu
extra-virgin olive oil|dầu ô liu nguyên chất
extra virgin olive oil|dầu ô liu nguyên chất
sesame oil|dầu mè
coconut oil|dầu dừa
palm oil|dầu cọ
sunflower oil|dầu hướng dương
cooking spray|dầu xịt chống dính

water|nước
cold water|nước lạnh
warm water|nước ấm
lukewarm water|nước ấm nhẹ
hot water|nước nóng
boiling water|nước sôi
ice|nước đá
crushed ice|đá đập nhỏ

garlic|tỏi
garlic powder|bột tỏi
granulated garlic|tỏi dạng hạt
garlic salt|muối tỏi
garlic paste|tỏi nghiền
minced garlic|tỏi băm
grated garlic|tỏi bào
onion|hành tây
onion powder|bột hành tây
chopped onion|hành tây thái nhỏ
finely-chopped onion|hành tây băm nhỏ
minced onion|hành tây băm
red onion|hành tây đỏ
white onion|hành tây trắng
yellow onion|hành tây vàng
shallot|hành tím
shallots|hành tím
green onion|hành lá
green onions|hành lá
spring onion|hành lá
scallion|hành lá
scallions|hành lá
chopped green onions|hành lá thái nhỏ

tomato|cà chua
tomatoes|cà chua
diced tomatoes|cà chua cắt hạt lựu
crushed tomatoes|cà chua nghiền
tomato paste|cà chua cô đặc
tomato sauce|sốt cà chua
carrot|cà rốt
potato|khoai tây
celery|cần tây
chopped celery|cần tây thái nhỏ
celery seed|hạt cần tây
bell pepper|ớt chuông
green bell pepper|ớt chuông xanh
lettuce|xà lách
avocado|quả bơ
mushroom|nấm
bitter melon|khổ qua
okra|đậu bắp
fresh okra|đậu bắp tươi
green beans|đậu cô ve
peas|đậu Hà Lan
frozen peas|đậu Hà Lan đông lạnh
frozen corn|ngô đông lạnh
black beans|đậu đen
kidney beans|đậu thận
chickpeas|đậu gà

ginger|gừng
ground ginger|bột gừng
powdered ginger|bột gừng
ginger paste|gừng nghiền
minced ginger|gừng băm
grated ginger|gừng bào
lemongrass|sả
galangal|riềng
turmeric|nghệ
ground turmeric|bột nghệ
turmeric powder|bột nghệ
cinnamon|quế
ground cinnamon|bột quế
cinnamon powder|bột quế
freshly-ground cinnamon|quế mới xay
nutmeg|nhục đậu khấu
ground nutmeg|bột nhục đậu khấu
cardamom|bạch đậu khấu
ground cardamom|bột bạch đậu khấu
cardamom powder|bột bạch đậu khấu
allspice|hạt tiêu Jamaica (allspice)
ground allspice|bột tiêu Jamaica (allspice)
ground cloves|bột đinh hương
cumin|thì là Ai Cập
ground cumin|bột thì là Ai Cập
cumin powder|bột thì là Ai Cập
cumin seeds|hạt thì là Ai Cập
coriander powder|bột hạt mùi
ground coriander|bột hạt mùi
fennel seeds|hạt tiểu hồi
fenugreek leaves|lá cỏ cà ri

pepper|tiêu
black pepper|tiêu đen
white pepper|tiêu trắng
black peppercorns|hạt tiêu đen
freshly ground black pepper|tiêu đen mới xay
coarsely-ground black pepper|tiêu đen xay thô
paprika|bột ớt paprika
ground paprika|bột ớt paprika
smoked paprika|bột ớt paprika hun khói
cayenne pepper|ớt cayenne
ground cayenne pepper|bột ớt cayenne
chili powder|bột ớt
chilli powder|bột ớt
chile powder|bột ớt
red chile powder|bột ớt đỏ
red pepper flakes|ớt đỏ khô nghiền
chipotle powder|bột ớt chipotle
lemon pepper|gia vị tiêu chanh
curry powder|bột cà ri
garam masala|hỗn hợp gia vị garam masala
mixed spice|hỗn hợp gia vị
italian seasoning|hỗn hợp gia vị kiểu Ý
berbere spice blend|hỗn hợp gia vị berbere

basil|húng quế
dried basil|húng quế khô
cilantro|rau mùi
fresh cilantro|rau mùi tươi
parsley|mùi tây
fresh parsley|mùi tây tươi
chopped parsley|mùi tây thái nhỏ
flat-leaf parsley|mùi tây lá phẳng
fresh cilantro or parsley|rau mùi hoặc mùi tây tươi
fresh parsley or cilantro|mùi tây hoặc rau mùi tươi
rosemary|hương thảo
dried rosemary|hương thảo khô
thyme|cỏ xạ hương
dried thyme|cỏ xạ hương khô
oregano|kinh giới oregano
dried oregano|kinh giới oregano khô
bay leaf|lá nguyệt quế
bay leaves|lá nguyệt quế
mint|bạc hà

mustard seeds|hạt mù tạt
dry mustard|bột mù tạt
dijon mustard|mù tạt Dijon
mayonnaise|sốt mayonnaise
ketchup|tương cà
soy sauce|nước tương
light soy sauce|nước tương nhạt
fish sauce|nước mắm
oyster sauce|dầu hào
hoisin sauce|tương hoisin
worcestershire sauce|sốt Worcestershire
barbecue sauce|sốt BBQ
tahini|sốt mè tahini

vinegar|giấm
white vinegar|giấm trắng
distilled white vinegar|giấm trắng chưng cất
apple cider vinegar|giấm táo
cider vinegar|giấm táo
rice vinegar|giấm gạo
rice wine vinegar|giấm rượu gạo
red wine vinegar|giấm rượu vang đỏ
white wine vinegar|giấm rượu vang trắng
balsamic vinegar|giấm balsamic

apple|táo
banana|chuối
peaches|quả đào
raisins|nho khô
lemon|chanh vàng
lemon juice|nước cốt chanh vàng
fresh lemon juice|nước cốt chanh vàng tươi
freshly-squeezed lemon juice|nước cốt chanh vàng mới vắt
freshly squeezed lemon juice|nước cốt chanh vàng mới vắt
lime juice|nước cốt chanh xanh
orange juice|nước cam
lemon zest|vỏ chanh vàng bào
dehydrated lemon peel|vỏ chanh vàng sấy khô
coconut|dừa
coconut milk|nước cốt dừa
shredded coconut|dừa nạo
desiccated coconut|dừa nạo sấy khô
apple jelly|thạch táo
maraschino cherries|quả anh đào maraschino

almonds|hạt hạnh nhân
chopped almonds|hạnh nhân thái nhỏ
walnuts|hạt óc chó
chopped walnuts|hạt óc chó thái nhỏ
pecans|hạt hồ đào
chopped pecans|hạt hồ đào thái nhỏ
chopped nuts|các loại hạt thái nhỏ
peanut butter|bơ đậu phộng
sesame seeds|hạt mè
ground sesame seeds|hạt mè xay

chicken|thịt gà
boneless chicken|thịt gà không xương
whole chicken|gà nguyên con
chicken breast|ức gà
chicken thigh|đùi gà
chicken gizzards|mề gà
chicken livers|gan gà
chicken fat|mỡ gà
pork|thịt heo
ground pork|thịt heo xay
pork loin|thịt thăn heo
pork chops|sườn cốt lết heo
bacon|thịt xông khói
beef|thịt bò
ground beef|thịt bò xay
shrimp|tôm

chicken broth|nước dùng gà
chicken stock|nước dùng gà
beef broth|nước dùng bò
beef stock|nước dùng bò
pork broth|nước dùng heo
pork stock|nước dùng heo
vegetable broth or water|nước dùng rau củ hoặc nước

rice|gạo
cooked rice|cơm đã nấu chín
uncooked rice|gạo sống
uncooked white rice|gạo trắng chưa nấu
long-grain rice|gạo hạt dài
corn tortilla chips|bánh tortilla ngô giòn
thousand island dressing|sốt Thousand Island
bagoong alamang|mắm tôm Philippines
""".strip()


def normalize(text):

    return " ".join(
        text.strip().casefold().split()
    )


def build_dictionary():

    result = {}

    for line in TERMS.splitlines():

        if not line.strip():
            continue

        name_en, name_vi = line.split("|", 1)

        result[normalize(name_en)] = (
            name_vi.strip()
        )

    return result


def atomic_save(path, content):

    temporary = path.with_suffix(".tmp")

    with temporary.open(
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            content,
            f,
            ensure_ascii=False,
            indent=2
        )

    temporary.replace(path)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--apply",
        action="store_true"
    )

    args = parser.parse_args()

    dictionary = build_dictionary()

    with CATALOG_FILE.open(
        encoding="utf-8"
    ) as f:

        catalog = json.load(f)

    with CACHE_FILE.open(
        encoding="utf-8"
    ) as f:

        translations = json.load(f)

    changes = []
    invalid = []

    changed_recipes = set()
    covered_names = set()
    remaining = Counter()

    total_lines = 0
    covered_lines = 0

    for recipe in catalog:

        recipe_id = recipe["id"]

        cached = translations.get(
            recipe_id
        )

        ingredients = recipe["ingredients"]

        total_lines += len(ingredients)

        # Thống kê độ phủ trên toàn catalog.
        for ingredient in ingredients:

            source_name = normalize(
                ingredient["nameEn"]
            )

            if source_name in dictionary:

                covered_names.add(source_name)
                covered_lines += 1

            else:

                remaining[source_name] += 1

        # Ba công thức đã chuẩn hóa thủ công
        # không cần sửa trong cache.
        if cached is None:
            continue

        names = cached.get("ingredientsVi")

        if (
            not isinstance(names, list)
            or len(names) != len(ingredients)
        ):

            invalid.append(recipe_id)
            continue

        for index, ingredient in enumerate(
            ingredients
        ):

            source_name = normalize(
                ingredient["nameEn"]
            )

            new_name = dictionary.get(
                source_name
            )

            if new_name is None:
                continue

            old_name = names[index]

            if old_name == new_name:
                continue

            changes.append({
                "recipeId": recipe_id,
                "sourceName": ingredient["nameEn"],
                "sourceText": ingredient.get(
                    "sourceText"
                ),
                "index": index,
                "before": old_name,
                "after": new_name
            })

            names[index] = new_name

            cached["reviewed"] = False

            changed_recipes.add(recipe_id)

    report = {
        "applied": args.apply,
        "catalogSize": len(catalog),
        "dictionarySize": len(dictionary),
        "coveredUniqueNames": len(covered_names),
        "totalIngredientLines": total_lines,
        "coveredIngredientLines": covered_lines,
        "coveragePercent": round(
            covered_lines / total_lines * 100,
            2
        ) if total_lines else 0,
        "changedRecipes": len(changed_recipes),
        "ingredientCorrections": len(changes),
        "invalidRecipes": invalid,
        "namesOutsideDictionary": len(remaining),
        "remainingNames": [
            {
                "nameEn": name,
                "count": count
            }
            for name, count in remaining.most_common()
        ],
        "changes": changes
    }

    atomic_save(
        REPORT_FILE,
        report
    )

    if args.apply:

        if invalid:

            raise ValueError(
                "Invalid cache records detected. "
                "Cache not changed."
            )

        if changes:

            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )

            backup = DATA_DIR / (
                f"recipe_translations_vi."
                f"{timestamp}.backup.json"
            )

            backup.write_bytes(
                CACHE_FILE.read_bytes()
            )

            atomic_save(
                CACHE_FILE,
                translations
            )

            print("Backup:", backup)

        atomic_save(
            DICTIONARY_FILE,
            dictionary
        )

        print("Changes applied.")

    else:

        print("Preview mode: cache not changed.")

    print("\n========== INGREDIENT TRANSLATION FIX ==========")

    print("Dictionary size:", len(dictionary))
    print("Covered unique names:", len(covered_names))
    print("Total ingredient lines:", total_lines)
    print("Covered ingredient lines:", covered_lines)
    print("Coverage:", report["coveragePercent"], "%")
    print("Changed recipes:", len(changed_recipes))
    print("Ingredient corrections:", len(changes))
    print("Invalid recipes:", len(invalid))
    print("Names outside dictionary:", len(remaining))
    print("Report:", REPORT_FILE)

    if args.apply:
        print("Dictionary:", DICTIONARY_FILE)


if __name__ == "__main__":
    main()
