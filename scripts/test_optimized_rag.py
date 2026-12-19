from services.recipe_personalizer import personalize_recipes
import json
import time

from services.optimized_rag import suggest_recipes


inventory = [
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
]


start = time.monotonic()

result = suggest_recipes(inventory)
print("Retrieval completed.")

result = personalize_recipes(result, inventory)

print(json.dumps(
    result,
    ensure_ascii=False,
    indent=2
))

print("\n========== SUMMARY ==========")

print("Total recipes:", len(result["recipes"]))

print(
    f"Response time: "
    f"{time.monotonic() - start:.2f} seconds"
)
