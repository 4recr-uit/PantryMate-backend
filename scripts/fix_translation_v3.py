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

REVIEW_FILE = DATA_DIR / "translation_review_combined.json"

REPORT_FILE = DATA_DIR / "translation_v3_report.json"


# =========================================
# RECIPE NAME CORRECTIONS
# =========================================
# Format: recipe ID | corrected Vietnamese name

NAME_FIXES_TEXT = """
0001|Sốt trộn salad từ nguyên liệu có sẵn
0031|Thạch rau câu
0039|Akabenz (Gà chiên kiểu Rwanda)
0059|Alicha Wot (Món hầm Ethiopia vị nhẹ)
0068|Bánh blondie hạnh nhân và kẹo bơ cứng
0077|Salad trái cây Ambrosia
0079|Sốt Marinara kiểu Mỹ I
0081|Salad khoai tây kiểu Mỹ I
0090|Appam (Bánh kếp gạo lên men)
0105|Thạch táo
0113|Nhân nhồi táo
0117|Bánh làm từ sốt táo
0129|Arroz Negro (Cơm mực kiểu Valencia)
0135|Ức vịt nướng kiểu châu Á
0136|Cá hồi nướng kiểu châu Á
0149|Mousse chocolate kiểu Atkins
0161|Awaze Tibs (Thịt xào cay kiểu Ethiopia)
0170|Sốt Babi Panggang
0193|Yến mạch nướng
0208|Sốt ướp giấm balsamic
0210|Sốt trộn salad giấm balsamic
0215|Bánh muffin chuối giòn
0219|Kem chuối II
0220|Bánh pie kem chuối I
0221|Bánh pie kem chuối II
0222|Bánh pie kem chuối giòn
0223|Cà ri chuối
0226|Bánh kếp chuối và nhục đậu khấu
0227|Bánh mì chuối hạt hồ đào
0240|Gia vị ướp gà nướng BBQ
0246|Hỗn hợp gia vị ướp BBQ
0250|Sốt BBQ II
0252|Sườn heo nướng BBQ
0257|Sốt cà chua cơ bản kiểu Ấn Độ
0265|Trứng bác cơ bản
0278|Món đậu hầm cay
0280|Canh đậu chay
0303|Thịt bò hầm I
0317|Trứng ngâm củ dền
0343|Thịt bò bison nướng khuôn
0346|Bizcochito (Bánh quy quế và hồi) I
0354|Siro tiêu đen
0357|Món mâm xôi đen nghiền
0358|Thanh bánh yến mạch mâm xôi đen không gluten
0362|Sốt trộn salad phô mai xanh
0363|Bánh pie kem việt quất
0364|Bánh muffin việt quất
0365|Bánh kếp việt quất
0369|Boerewors (Xúc xích Nam Phi)
0375|Kem custard nấu
0388|Booyah (Gà hầm rau củ)
0389|Borhani (Đồ uống sữa chua gia vị)
0391|Đậu nướng kiểu Boston
0403|Bánh muffin cám ngũ cốc
0409|Bánh pudding bánh mì
0413|Khoai tây múi cau tẩm vụn bánh mì
0421|Nhân nhồi bánh mì brioche
0430|Sốt thịt nâu
0431|Bát cơm gạo lứt cho bữa sáng
0432|Cơm gạo lứt đút lò
0433|Cơm gạo lứt với thịt gà tây xay
0439|Bánh quy đường nâu và nhục đậu khấu
0446|Trà sữa trân châu
0471|Canh bí hồ lô
0474|Buuz (Bánh bao nhân thịt Mông Cổ)
0475|Buñuelos (Bánh chiên ngọt)
0488|Salad bắp cải
0490|Cachapa (Bánh kếp ngô Venezuela)
0491|Cachupa (Ngô hầm kiểu Cabo Verde)
0495|Cơm đậu đỏ kiểu Cajun
0500|Gà cà ri kiểu California
0501|Salsa đào kiểu California
0528|Sốt caramel II
0530|Dứa caramel hóa
0531|Sốt mâm xôi đỏ caramel hóa
0535|Carquinyoli (Bánh quy hạnh nhân Catalan)
0545|Pudding cà rốt
0554|Súp lơ trắng với phô mai
0557|Sốt ớt cayenne
0576|Salad măng tây nướng
0587|Trứng chiên phô mai
0589|Nhân phô mai cho bánh pierogi
0591|Nhân phô mai cho ravioli
0594|Bánh mì Pháp phết phô mai
0600|Nhân bánh mì ngô với phô mai mascarpone
0609|Bánh pie trái cây anh đào và quả mọng
0619|Gà và bông cải xanh đút lò
0621|Mì Ý với gà sốt Alfredo
0650|Bánh nướng nhân thịt gà I
0653|Salad cơm và thịt gà
0668|Gà với cam, rau chân vịt và cà chua bi
0671|Bít tết bò tẩm bột chiên
0672|Masaledaar Chole (Cà ri đậu gà)
0675|Bánh chiên kiểu omelette từ bột đậu gà
0677|Chikanda (Xúc xích từ củ lan Zambia)
0691|Bánh thanh hạt và chà là kiểu Chinese Chews
0696|Gia vị ướp BBQ chipotle
0702|Gà chiên vị chipotle
0716|Nanaimo Bar (Bánh chocolate và custard nhiều lớp)
0722|Bánh cheesecake chocolate
0733|Bánh quy bí đỏ và hạt chocolate
0734|Bánh muffin chocolate với hạt chocolate
0745|Mì chocolate với sốt vani
0749|Kem phủ chocolate và kem chua
0753|Bánh chocolate bí ngòi
0758|Cholley (Cà ri đậu gà)
0784|Vụn bánh mì nướng vị quế
0795|Bột ngàn lớp cổ điển
0804|Chutney dừa kiểu Bắc Ấn Độ
0809|Pudding dừa I
0810|Pudding dừa II
0823|Thịt bò hầm rượu Cognac
0840|Gà hầm rượu vang I
0850|Súp ngô II
0851|Xúc xích tẩm bột ngô chiên
0858|Bánh mì ngô và thịt gà đút lò
0861|Bí ngòi nhồi bánh mì ngô
0867|Soufflé ngô
0871|Trứng với phô mai cottage
0872|Bánh kếp phô mai cottage
0873|Gà chiên kiểu đồng quê
0881|Canapé thịt cua
0882|Nhân thịt cua cho ravioli
0883|Quesadilla cua với salsa xoài
0892|Bánh su kem
0896|Trứng bác béo mịn với tinh bột ngô
0897|Sinh tố kem béo
0905|Mực chiên giòn
0935|Salad dưa leo và cà chua
0942|Cơm vị cà ri
0944|Cà ri gà I
0945|Cà ri gà II
0946|Cơm chiên cà ri
0949|Bánh pie custard
0955|Daigakuimo (Khoai lang phủ đường kiểu Nhật)
0968|Bánh thanh chà là
0969|Bánh thanh chà là và các loại hạt
0971|Bánh vuông chà là
0972|Pizza đế sâu
0983|Muthiya (Viên bột mì và bột đậu gà chiên)
0989|Trứng chiên kiểu Denver
0995|Salad dưa leo và thì là
0997|Diri Na Njar (Cơm rau củ gia vị kiểu Chad)
1004|Bánh dứa úp ngược Dole
1006|Flan kiểu Cộng hòa Dominica
1018|Canh hai loại đậu Hà Lan
1019|Dovga (Canh sữa chua Azerbaijan)
1021|Bơ đun chảy
1038|Duonos Gira (Đồ uống lúa mạch đen Lithuania)
1054|Sinh tố cam đơn giản
1058|Canh cưới kiểu Ý đơn giản
1067|Súp lươn
1081|Cơm trứng
1101|Chim bồ câu nướng kiểu Ai Cập
1103|Đậu lăng hầm kiểu Ai Cập
1107|Đậu bắp hầm kiểu Ai Cập
1108|Cơm Ai Cập với mì sợi nhỏ
1139|Táo nhồi quế và nho khô
1146|Faina (Bánh dẹt bột đậu gà)
1149|Salad falafel
1151|Trứng chiên frittata nấm chanterelle
1192|Vỏ bánh pie nhiều lớp giòn
1221|Mì Ý trứng tươi
1231|Viên phô mai chiên với xúc xích
1253|Bhatoora (Bánh mì chiên)
1263|Salad Frog's Eye
1275|Bánh mì chiên I
1280|Kem phủ fudge
1281|Fuk-Thong Pad Khai (Bí đỏ xào kiểu Thái)
1312|Gà với tỏi và chanh
1317|Sốt trộn salad tỏi và mùi tây
1318|Sườn cốt lết heo với tỏi và nấm đen
1330|Gà sốt kiểu Tướng Tso
1334|Salad khoai tây kiểu Đức
1337|Germknödel (Bánh bao mứt mận và hạt anh túc)
1346|Viên thịt lớn nhồi spaghetti
1349|Cơm chiên rượu gin
1358|Đào nướng phủ sốt gừng
1368|Thịt chay từ gluten
1369|Bánh phô mai dê
1383|Vỏ bánh pie của bà
1397|Đậu cô ve đút lò
1398|Đậu cô ve đút lò thuần chay
1399|Đậu cô ve đút lò với ớt pimento
1409|Cà tím nướng
1410|Chuối nướng với siro cà phê
1464|Má cá halibut xào
1468|Bánh crepe giăm bông và phô mai
1477|Hamli (Rau chân vịt hầm kiểu Ethiopia)
1488|Khoai tây hash brown đút lò
1495|Meringue hạt phỉ
1496|Bánh torte hạt phỉ
1499|Bánh kếp Henry Thiele
1522|Thịt thăn heo cho dịp lễ
1528|Sốt táo tự làm
1541|Bơ đậu phộng tự làm
1543|Vỏ bánh pie tự làm
1557|Sốt ướp mật ong và bourbon
1561|Thăn heo mật ong và chanh xanh
1563|Sốt salad mật ong và mù tạt
1574|Chocolate nóng
1575|Chocolate nóng vị cam
1592|Hummus đậu gà nảy mầm
1594|Hutspot (Rau củ nghiền kiểu Hà Lan)
1608|Idiyappam (Mì gạo Nam Ấn Độ)
1609|Idli (Bánh gạo và đậu đen hấp)
1639|Pudding kiểu Ấn Độ
1640|Cơm kiểu Ấn Độ
1663|Salad Israel
1674|Cơm pilaf kiểu Ý
1685|Món hầm cay Jailhouse Chili
1691|Mứt trái cây
1696|Gà chiên dạng que với sốt mật ong mù tạt Jamaica
1717|Ka'ak (Bánh quy mặn hình vòng)
1728|Kanda (Món hầm đậu phộng)
1729|Kanom Piak Poon (Pudding dừa và lá dứa Thái)
1747|Kele Ka Halwa (Chuối chiên trong sữa)
1753|Bánh pie chanh Key lime phủ meringue
1754|Key Wat (Món hầm đỏ Ethiopia)
1761|Khao Pad (Cơm chiên kiểu Thái)
1765|Kheer (Pudding gạo)
1773|Kik Alicha (Đậu Hà Lan vàng tách đôi hầm)
1783|Koeksisters (Bánh chiên tết ngâm siro)
1787|Komle (Viên khoai tây kiểu Na Uy)
1796|Krummelpap (Cháo ngô Nam Phi)
1800|Kuih Lapis (Bánh hấp nhiều lớp Malaysia)
1807|Kunun Tamba (Cháo kê ngón tay)
1844|Lefse (Bánh dẹt khoai tây Na Uy)
1846|Bánh kếp chanh vàng và việt quất
1847|Bánh chanh vàng phủ sốt chanh
1850|Kem chanh lemon curd
1853|Kem phủ chanh
1857|Bánh pie chanh phủ meringue kiểu Mỹ
1859|Bánh pie chanh phủ meringue thuần chay
1863|Bánh muffin chanh và hạt anh túc
1864|Bánh kếp chanh và hạt anh túc
1865|Bánh pound cake chanh
1867|Cơm chanh
1868|Thăn heo với chanh và hương thảo
1870|Bánh bông lan chanh
1879|Cà ri đậu lăng, khoai tây và cà chua
1889|Cá chiên kiểu Liberia
1891|Khoai lang chiên phồng kiểu Liberia
1910|Locrio (Cơm gà kiểu Dominica)
1923|Luciabullar (Bánh mì nghệ tây Bắc Âu)
1924|Lumanda (Đậu bắp hầm kiểu Zambia)
1946|Maffé (Món hầm đậu phộng Tây Phi) III
1953|Maja Blanca (Pudding nước cốt dừa)
1965|Mandazi (Bánh donut Đông Phi)
1968|Cà ri xoài và đậu Hà Lan vàng
1972|Chutney xoài dạng miếng
1982|Chuối nướng phủ siro lá phong và thì là Ai Cập
1987|Sườn BBQ phủ siro lá phong
1992|Dưa leo và hành tây ngâm
2014|Khoai lang nghiền
2036|Viên chay
2045|Thịt bò hầm kiểu Địa Trung Hải
2060|Mesir Wat (Đậu lăng hầm cay Ethiopia)
2069|Cơm kiểu Mexico I
2070|Cơm kiểu Mexico II
2077|Sốt táo làm bằng lò vi sóng
2081|Pudding chocolate bằng lò vi sóng
2083|Cháo yến mạch bằng lò vi sóng
2084|Kẹo đậu phộng giòn bằng lò vi sóng
2089|Cơm basmati nấu bằng lò vi sóng
2136|Mohingha (Bún cá kiểu Myanmar)
2138|Bánh quy mật rỉ đường
2139|Kẹo dẻo mật rỉ đường
2142|Bánh mì xé Monkey Bread I
2164|Cà ri đậu xanh và gạo lứt
2203|Sốt pesto lá tầm ma
2204|Vỏ bánh pie dễ làm
2271|Bánh cuộn nhân trứng Nigeria
2375|Bánh yến mạch North Staffordshire
2390|Cháo yến mạch
2393|Bánh waffle yến mạch và chuối
2394|Bánh quy yến mạch và hạt chocolate I
2395|Bánh quy yến mạch và hạt chocolate II
2396|Bánh quy yến mạch và hạt chocolate III
2399|Bánh muffin yến mạch
2400|Bánh quy yến mạch và nho khô
2457|Khoai lang phủ sốt cam
2474|Pabellón Criollo (Cơm đậu và thịt bò Venezuela)
2492|Mì xào kiểu Thượng Hải
2500|Bánh kếp kiểu Bắc Mỹ
2503|Mì fusilli pancetta với sốt kem hành tím và thảo mộc
2518|Bánh cà rốt hạnh nhân dịp Passover
2519|Bánh chocolate hạt phỉ dịp Passover
2537|Mì Ý, thịt và phô mai đút lò
2540|Marmeladetascherl (Bánh nướng nhân mứt)
2541|Bột làm vỏ bánh
2547|Súp lạnh gazpacho đào và cà chua
2548|Chutney đào
2549|Bánh cobbler đào
2551|Bánh pie đào
2552|Sinh tố đào, dâu tây và kem
2553|Kẹo đậu phộng giòn
2555|Cháo yến mạch chuối và bơ đậu phộng
2556|Sinh tố chuối và bơ đậu phộng
2557|Bánh quy bơ đậu phộng
2558|Bánh quy bơ đậu phộng không trứng
2563|Sốt cà ri đậu phộng
2564|Sữa đậu phộng
2566|Sốt đậu phộng thuần chay
2568|Chutney lê
2573|Bánh blondie hạt hồ đào
2587|Salad mì Ý với xúc xích pepperoni
2603|Bánh cobbler đào vị picante
2605|Aavakaaya (Xoài xanh ngâm)
2606|Cá trích ngâm
2618|Cà ri dứa
2619|Cơm chiên dứa
2621|Món ăn kèm từ dứa
2624|Bánh dứa úp ngược I
2625|Bánh dứa úp ngược làm bằng chảo
2657|Pączki (Bánh donut Ba Lan)
2665|Thịt heo và đậu lima áp chảo
2687|Nhân khoai tây và tỏi cho ravioli
2699|Kugel khoai tây
2702|Trứng chiên khoai tây
2712|Canh khoai tây
2716|Cà ri khoai tây và đậu gà
2743|Muhallebi (Pudding hạt dẻ cười và nước hoa hồng)
2744|Pudina Hilsa (Cá kiểu Bengal với bạc hà)
2757|Bánh mì bí đỏ I
2758|Bánh mì bí đỏ II
2761|Bánh muffin bí đỏ
2762|Bánh pie bí đỏ I
2763|Bánh pie bí đỏ II
2765|Risotto bí đỏ
2766|Bánh cuộn bí đỏ
2790|Món mì Ý và thịt bò đút lò nhanh
2796|Nước chanh có ga
2800|Salad rau quinoa với sốt đậu phộng
2806|Củ cải hầm
2807|Bánh tart củ cải
2817|Bánh thanh mâm xôi đỏ
2818|Alexandertorte (Bánh nhân mâm xôi đỏ)
2821|Bánh quy bơ thanh mâm xôi đỏ
2840|Bánh đại hoàng
2845|Nước ép đại hoàng
2846|Mứt đại hoàng
2847|Bánh pie đại hoàng
2850|Cơm và đậu kiểu Jamaica
2862|Cơm pilaf
2867|Cơm đậu đen
2882|Riz Gras (Cơm chiên Tây Phi)
2890|Thăn heo nướng nhồi nam việt quất
2906|Khoai tây vỏ đỏ nướng
2912|Kem Rocky Road
2922|Canh quả tầm xuân
2926|Bánh mì hương thảo
2932|Cá hồi nướng với hương thảo
2933|Rosogulla (Viên sữa Bengal ngâm siro)
2938|Roz bel Laban (Pudding gạo Ai Cập)
2943|Rumaki (Gan gà và củ năng cuộn thịt xông khói)
2948|Thịt dê xiên nướng Rwanda
2958|Cơm nghệ tây
2960|Cơm ngọt nghệ tây
2973|Spaghetti cá hồi
2981|Cơm chiên cá muối
3014|Sốt mù tạt mặn
3029|Cơm chiên hải sản
3038|Tiêu trộn gia vị
3041|Salad rong biển
3042|Sega Wat (Thịt bò hầm cay Ethiopia)
3051|Pudding semolina
3055|Sốt ướp mè và gừng
3056|Sữa mè
3057|Salad mì sốt mè
3077|Shiro (Đậu gà hoặc đậu lăng hầm Ethiopia)
3083|Bột vỏ bánh giòn
3084|Bánh Shrewsbury
3087|Cà ri tôm
3127|Sườn non heo nấu chậm
3129|Gà nấu chậm với sốt kem
3134|Burrito cá hồi xông khói
3136|Sốt chấm cá hồi xông khói
3137|Nhân cá hồi xông khói cho ravioli
3157|Socca (Bánh dẹt bột đậu gà kiểu Ý)
3196|Sườn cừu với nước tương và mù tạt
3216|Trứng chiên kiểu Tây Ban Nha
3217|Trứng chiên khoai tây kiểu Tây Ban Nha
3218|Cơm kiểu Tây Ban Nha
3232|Canh bí đỏ gia vị
3238|Gà cay đút lò
3241|Canh đậu gà cay
3245|Salad cua và rau arugula cay
3258|Canh cà chua cay
3261|Nhân rau chân vịt và ricotta cho ravioli
3262|Sốt chấm rau chân vịt và atisô
3270|Salad rau chân vịt
3278|Salad rau mầm
3299|Bánh bao hấp nhân thịt heo BBQ
3301|Cơm hấp
3306|Hàu hầm II
3308|Pudding chà là dẻo
3315|Tôm xào bông cải xanh
3322|Sinh tố dâu tây và chuối
3327|Sữa chua đông lạnh vị dâu tây
3331|Bánh pie dâu tây và đại hoàng
3332|Bánh strawberry shortcake
3339|Struffoli (Bánh bột chiên mật ong kiểu Naples)
3344|Bánh mì kiểu Pháp có nhân
3351|Thịt heo nướng nhồi nhân
3356|Nhân nhồi
3369|Suqaar (Thịt xào gia vị Somali)
3370|Bojo (Món tráng miệng sắn và dừa Suriname)
3376|Thịt viên kiểu Thụy Điển II
3395|Bánh masa ngọt với sốt chocolate hạt phỉ
3399|Bánh cobbler đào ngọt
3402|Khoai lang phủ vụn giòn
3404|Khoai lang xào mật ong
3453|Gà tẩm bột chiên vị chanh
3472|Trứng ngâm trà
3473|Tegabino Shiro (Sốt đậu gà gia vị Ethiopia)
3475|Tembleque (Pudding dừa Puerto Rico)
3487|Teurgoule (Pudding gạo quế kiểu Normandy)
3498|Cơm chiên đậu phộng kiểu Thái
3499|Cơm chiên đậu phộng kiểu Thái thuần chay
3501|Bua Loi (Viên bột gạo trong nước cốt dừa)
3507|Thobwa la Mtedza (Đồ uống hạt mè Malawi)
3510|Salad ba loại đậu
3515|Bánh bao momos nhân thịt Tây Tạng
3548|Canh cà chua húng quế với bánh mì nướng tỏi
3553|Tương cà
3591|Shkembe Chorba (Canh lòng bò)
3598|Salad cá ngừ và thảo mộc
3606|Cơm cá ngừ đút lò
3612|Bánh biscuit với thịt gà tây
3660|Kem vani từ custard
3661|Kem vani không trứng
3665|Nước dùng thịt bê
3666|Thịt bê với đậu lima
3684|Thịt hươu kiểu Ý
3687|Vetkoek (Bánh bột chiên Nam Phi)
3699|Bánh Wacky
3725|Canh đậu trắng với húng quế, hương thảo và bánh mì tỏi
3726|Bánh cheesecake chocolate trắng
3728|Bia mật ong White House Honey Ale
3735|Bánh kếp bột mì nguyên cám
3736|Bánh kếp bột mì nguyên cám thuần chay
3742|Sườn bò hầm rượu vang
3771|Yetakelt Alicha (Rau củ hầm Ethiopia)
3772|Yetakelt Wot (Rau củ hầm cay Ethiopia)
3774|Yetsom Shiro (Đậu gà hầm thuần chay Ethiopia)
3775|Cơm chiên Dương Châu
3777|Bánh mì sữa chua
3790|Thịt bò hầm kiểu Zambia
3796|Zereshk Palau (Cơm Iran với quả barberry) II
3801|Zimtsterne (Bánh quy hình sao vị quế Đức)
3802|Zippuli (Bánh khoai tây và phô mai chiên kiểu Ý)
3803|Zitumbuwa (Bánh kếp chuối Malawi)
3806|Bánh mì bí ngòi
3808|Bánh pie bí ngòi
""".strip()


# =========================================
# INGREDIENT DICTIONARY EXTENSION
# =========================================

INGREDIENT_FIXES_TEXT = """
vegetable oil for brushing griddle|dầu thực vật để phết mặt chảo
red wine|rượu vang đỏ
white wine|rượu vang trắng
dry white wine|rượu vang trắng khô
dark rum|rượu rum sẫm màu
rum|rượu rum
brandy|rượu brandy
cognac|rượu cognac
sherry|rượu sherry
coffee liqueur|rượu mùi cà phê
sake|rượu sake
mirin|rượu gia vị mirin

freshly-squeezed lime juice|nước cốt chanh xanh mới vắt
freshly squeezed lime juice|nước cốt chanh xanh mới vắt
juice of 1 lemon|nước cốt một quả chanh vàng
zest of 1 lemon|vỏ bào của một quả chanh vàng
grated lemon zest|vỏ chanh vàng bào
finely-grated lemon zest|vỏ chanh vàng bào mịn
orange zest|vỏ cam bào
grated orange peel|vỏ cam bào
apple juice|nước ép táo
apple cider|nước táo cider
lime|chanh xanh

confectioners' sugar|đường bột
confectioner's sugar|đường bột
castor sugar|đường hạt mịn
palm sugar|đường thốt nốt
jaggery|đường jaggery chưa tinh luyện
unrefined sugar|đường chưa tinh luyện
packed light brown sugar|đường nâu nhạt nén chặt
blackstrap molasses|mật rỉ đường đậm đặc
black treacle|mật đường đen

cold butter|bơ lạnh
warm milk|sữa ấm
lukewarm milk|sữa ấm nhẹ
yoghurt|sữa chua
double cream|kem sữa hàm lượng béo cao
half-and-half|hỗn hợp sữa và kem
crème fraîche|kem chua crème fraîche
low-fat sour cream|kem chua ít béo
cultured buttermilk|sữa bơ lên men
cottage cheese|phô mai cottage
ricotta or cottage cheese|phô mai ricotta hoặc cottage
freshly grated parmesan cheese|phô mai Parmesan mới bào
freshly-grated parmesan|phô mai Parmesan mới bào
shredded monterey jack cheese|phô mai Monterey Jack bào sợi

almond flour|bột hạnh nhân
ground almonds|hạnh nhân xay
chickpea flour|bột đậu gà
corn meal|bột ngô xay
all purpose flour|bột mì đa dụng
sifted flour|bột mì đã rây
sifted all-purpose flour|bột mì đa dụng đã rây
unbleached all-purpose flour|bột mì đa dụng không tẩy trắng
fine semolina|bột semolina mịn
glutinous rice flour|bột nếp
wheat germ|mầm lúa mì
puffed rice cereal|ngũ cốc gạo nổ
elbow macaroni|mì ống cong macaroni
uncooked spaghetti|mì spaghetti chưa nấu

puff pastry|bột ngàn lớp
1 sheet puff pastry|bột ngàn lớp
panko or fine dry breadcrumbs|vụn bánh mì panko hoặc vụn bánh mì khô mịn
dried yeast|men nở khô
fresh yeast|men nở tươi

dried apples|táo khô
dried cranberries|nam việt quất khô
white raisins|nho khô vàng
raspberries|quả mâm xôi đỏ
frozen raspberries|mâm xôi đỏ đông lạnh
fresh strawberries|dâu tây tươi
strawberries|dâu tây
mandarin oranges|quýt
cherry pie filling|nhân bánh pie anh đào
jam|mứt trái cây
miniature marshmallows|kẹo marshmallow nhỏ
pumpkin purée|bí đỏ nghiền
rhubarb|đại hoàng
grated coconut|dừa nạo
cashews|hạt điều
pistachios|hạt dẻ cười

1 garlic clove|tỏi
2 garlic cloves|tỏi
3 garlic cloves|tỏi
4 garlic cloves|tỏi
chopped garlic|tỏi thái nhỏ
2 green onions|hành lá
1 green bell pepper|ớt chuông xanh
bell peppers|ớt chuông
1 cucumber|dưa leo
1 hot pepper|ớt cay
bean sprouts|giá đỗ
russet potatoes|khoai tây Russet
spinach|rau chân vịt
broccoli florets|bông cải xanh
stewed tomatoes|cà chua hầm
dried minced onion|hành tây băm khô
dried chickpeas|đậu gà khô
red lentils|đậu lăng đỏ
refried beans|đậu nghiền chiên lại
capers|nụ bạch hoa ngâm

chopped fresh parsley|mùi tây tươi thái nhỏ
dried parsley|mùi tây khô
chopped cilantro|rau mùi thái nhỏ
chopped fresh cilantro|rau mùi tươi thái nhỏ
fresh basil|húng quế tươi
fresh rosemary|hương thảo tươi
fresh ginger|gừng tươi
marjoram|rau marjoram
grated nutmeg|nhục đậu khấu bào
freshly-ground cumin|thì là Ai Cập mới xay
coriander seeds|hạt mùi
ground white pepper|tiêu trắng xay
ground red pepper|ớt đỏ xay
sweet paprika|bột ớt paprika ngọt
red pepper flake|ớt đỏ khô nghiền
crushed red pepper flakes|ớt đỏ khô nghiền
crushed red pepper|ớt đỏ nghiền
rock salt|muối hạt
salt and pepper|muối và tiêu
ground cayenne pepper (adjust according to spice preference)|bột ớt cayenne tùy khẩu vị

mustard|mù tạt
mustard powder|bột mù tạt
dry mustard powder|bột mù tạt
dark soy sauce|nước tương đậm
malt vinegar|giấm mạch nha
hot apple cider vinegar|giấm táo nóng
hot sauce|sốt ớt cay
curry paste|gia vị cà ri dạng sệt
garlic chili sauce|sốt tỏi ớt
adobo sauce|sốt adobo
tomato ketchup|tương cà
peanut oil|dầu đậu phộng

bittersweet chocolate|chocolate đắng ngọt
unsweetened chocolate|chocolate không đường
unsweetened baking chocolate|chocolate làm bánh không đường
white chocolate chips|hạt chocolate trắng
semi-sweet chocolate|chocolate bán ngọt
semi-sweet chocolate chips|hạt chocolate bán ngọt
instant coffee powder|bột cà phê hòa tan
instant espresso powder|bột espresso hòa tan

1 standard egg|trứng
standard eggs|trứng
shredded cooked chicken|thịt gà chín xé sợi
cooked bacon|thịt xông khói đã nấu chín
low-sodium chicken broth|nước dùng gà ít muối
beef broth or water|nước dùng bò hoặc nước
cream of chicken soup|súp kem gà
cream of mushroom soup|súp kem nấm
lean beef|thịt bò nạc
ground chuck|thịt vai bò xay
pork shoulder|thịt vai heo
boneless pork loin roast|thịt thăn heo không xương để nướng
4 boneless skinless chicken breasts|ức gà không xương không da
1 slab pork spareribs|sườn heo nguyên tảng

cooked brown rice|cơm gạo lứt đã nấu chín
basmati rice|gạo basmati
white rice|gạo trắng
""".strip()


def normalize(value):

    return " ".join(
        value.strip().casefold().split()
    )


def load_json(path):

    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save_json(path, content):

    temporary = path.with_suffix(".v3.tmp")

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


def parse_dictionary(text):

    result = {}

    for line in text.splitlines():

        if not line.strip():
            continue

        source, translated = line.split("|", 1)

        result[normalize(source)] = translated.strip()

    return result


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--apply",
        action="store_true"
    )

    args = parser.parse_args()

    catalog = load_json(CATALOG_FILE)
    translations = load_json(CACHE_FILE)
    dictionary = load_json(DICTIONARY_FILE)
    review = load_json(REVIEW_FILE)

    old_dictionary_size = len(dictionary)

    name_fixes = {}

    for line in NAME_FIXES_TEXT.splitlines():

        if not line.strip():
            continue

        number, translated = line.split("|", 1)

        name_fixes[f"recipe_{number}"] = (
            translated.strip()
        )

    ingredient_fixes = parse_dictionary(
        INGREDIENT_FIXES_TEXT
    )

    dictionary.update(ingredient_fixes)

    reviewed_sources = {
        item["recipeId"]: item
        for item in review["recipeNames"]
    }

    stats = Counter()

    changes = []
    skipped = []
    invalid = []

    changed_recipes = set()

    covered_names = set()
    remaining_names = Counter()

    total_lines = 0
    covered_lines = 0

    for recipe in catalog:

        recipe_id = recipe["id"]

        ingredients = recipe["ingredients"]

        cached = translations.get(recipe_id)

        total_lines += len(ingredients)

        # Thống kê coverage
        for ingredient in ingredients:

            key = normalize(
                ingredient["nameEn"]
            )

            if key in dictionary:

                covered_lines += 1
                covered_names.add(key)

            else:

                remaining_names[key] += 1

        if cached is None:
            continue

        if (
            not isinstance(cached.get("ingredientsVi"), list)
            or not isinstance(cached.get("stepsVi"), list)
            or len(cached["ingredientsVi"]) != len(ingredients)
            or len(cached["stepsVi"])
                != len(recipe.get("stepsEn", []))
        ):

            invalid.append(recipe_id)
            continue

        # =================================
        # Sửa tên món
        # =================================

        if recipe_id in name_fixes:

            original = reviewed_sources.get(
                recipe_id
            )

            new_name = name_fixes[recipe_id]

            if (
                original is None
                or original["nameEn"] != recipe["nameEn"]
            ):

                skipped.append({
                    "recipeId": recipe_id,
                    "reason": "source_name_mismatch"
                })

            elif (
                cached["nameVi"] != original["nameVi"]
                and cached["nameVi"] != new_name
            ):

                # Tránh ghi đè tên đã được
                # chỉnh sửa sau khi tạo audit.

                skipped.append({
                    "recipeId": recipe_id,
                    "reason": "translation_changed_since_audit"
                })

            elif cached["nameVi"] != new_name:

                changes.append({
                    "recipeId": recipe_id,
                    "field": "nameVi",
                    "source": recipe["nameEn"],
                    "before": cached["nameVi"],
                    "after": new_name
                })

                cached["nameVi"] = new_name
                cached["reviewed"] = False

                stats["nameCorrections"] += 1

                changed_recipes.add(recipe_id)

        # =================================
        # Sửa tên nguyên liệu
        # =================================

        for index, ingredient in enumerate(
            ingredients
        ):

            key = normalize(
                ingredient["nameEn"]
            )

            new_name = dictionary.get(key)

            if new_name is None:
                continue

            old_name = cached["ingredientsVi"][index]

            if old_name == new_name:
                continue

            changes.append({
                "recipeId": recipe_id,
                "field": "ingredientsVi",
                "index": index,
                "source": ingredient["nameEn"],
                "sourceText": ingredient.get("sourceText"),
                "before": old_name,
                "after": new_name
            })

            cached["ingredientsVi"][index] = new_name

            cached["reviewed"] = False

            stats["ingredientCorrections"] += 1

            changed_recipes.add(recipe_id)

    report = {
        "applied": False,
        "catalogSize": len(catalog),
        "cachedTranslations": len(translations),
        "oldDictionarySize": old_dictionary_size,
        "dictionarySize": len(dictionary),
        "coveredUniqueNames": len(covered_names),
        "totalIngredientLines": total_lines,
        "coveredIngredientLines": covered_lines,
        "coveragePercent": round(
            covered_lines / total_lines * 100,
            2
        ) if total_lines else 0,
        "changedRecipes": len(changed_recipes),
        "nameCorrections": stats["nameCorrections"],
        "ingredientCorrections": stats["ingredientCorrections"],
        "invalidRecipes": invalid,
        "skipped": skipped,
        "remainingUniqueNames": len(remaining_names),
        "remainingNames": [
            {
                "nameEn": name,
                "count": count
            }
            for name, count in remaining_names.most_common()
        ],
        "changes": changes
    }

    if args.apply:

        if invalid:

            save_json(REPORT_FILE, report)

            raise ValueError(
                "Invalid translations detected. "
                "Cache not changed."
            )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        for path in [
            CACHE_FILE,
            DICTIONARY_FILE
        ]:

            backup = path.with_name(
                f"{path.stem}.{timestamp}.backup.json"
            )

            backup.write_bytes(
                path.read_bytes()
            )

            print("Backup:", backup)

        save_json(
            CACHE_FILE,
            translations
        )

        save_json(
            DICTIONARY_FILE,
            dictionary
        )

        report["applied"] = True

    save_json(
        REPORT_FILE,
        report
    )

    print("\n========== TRANSLATION V3 ==========")

    for key, value in report.items():

        if key not in [
            "changes",
            "remainingNames",
            "skipped"
        ]:

            print(f"{key}: {value}")

    print("Report:", REPORT_FILE)


if __name__ == "__main__":
    main()
