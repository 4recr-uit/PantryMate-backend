import time

from services.optimized_rag import suggest_recipes


test_cases = {

    "Trung sua bot mi": [
        {
            "name": "Trứng",
            "quantity": 5,
            "unit": "quả",
            "daysUntilExpiry": 3
        },
        {
            "name": "Sữa",
            "quantity": 500,
            "unit": "ml",
            "daysUntilExpiry": 1
        },
        {
            "name": "Bột mì",
            "quantity": 300,
            "unit": "g",
            "daysUntilExpiry": 30
        }
    ],

    "Thit ga ca chua hanh tay": [
        {
            "name": "Thịt gà",
            "quantity": 500,
            "unit": "g",
            "daysUntilExpiry": 2
        },
        {
            "name": "Cà chua",
            "quantity": 3,
            "unit": "quả",
            "daysUntilExpiry": 1
        },
        {
            "name": "Hành tây",
            "quantity": 2,
            "unit": "cái",
            "daysUntilExpiry": 5
        }
    ],

    "Thit heo gao toi": [
        {
            "name": "Thịt heo",
            "quantity": 300,
            "unit": "g",
            "daysUntilExpiry": 1
        },
        {
            "name": "Gạo",
            "quantity": 500,
            "unit": "g",
            "daysUntilExpiry": 90
        },
        {
            "name": "Tỏi",
            "quantity": 50,
            "unit": "g",
            "daysUntilExpiry": 10
        }
    ]
}


for name, inventory in test_cases.items():

    print("\n================================")
    print("TEST:", name)
    print("================================")

    start = time.monotonic()

    result = suggest_recipes(inventory)

    for index, recipe in enumerate(
        result["recipes"],
        start=1
    ):

        print(f"\n{index}. {recipe['name']}")

        print("Language:", recipe["language"])

        print(
            "Final score:",
            recipe["scores"]["finalScore"]
        )

        print(
            "Missing ingredients:",
            len(recipe["missingIngredients"])
        )

        print(
            "Matched inventory:",
            recipe["matchedInventoryNames"]
        )

        print(
            "Main ingredient score:",
            recipe["scores"]["mainIngredientScore"]
        )

        print(
            "Query coverage:",
            recipe["scores"]["queryScore"]
        )

    print(
        "\nTotal recipes:",
        len(result["recipes"])
    )

    print(
        f"Response time: "
        f"{time.monotonic() - start:.2f}s"
    )
