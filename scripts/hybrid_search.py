import json
import re
from pathlib import Path

import chromadb
import ollama

BASE_DIR = Path(__file__).resolve().parent.parent

with open(
    BASE_DIR / "data/processed/ingredient_aliases.json",
    encoding="utf-8"
) as f:
    aliases = json.load(f)

client = chromadb.PersistentClient(
    path=str(BASE_DIR / "data/chroma_db")
)

collection = client.get_collection(
    name="pantrymate_recipes",
    embedding_function=None
)


def normalize_ingredient(name):

    name = name.strip().casefold()

    for canonical, variants in aliases.items():
        if name == canonical or name in variants:
            return canonical

    return name


def match_ingredient(ingredient, recipe_ingredients):

    variants = aliases.get(ingredient, [ingredient])

    for line in recipe_ingredients:

        line = line.casefold()

        # Tránh một số trường hợp khớp sai phổ biến
        if ingredient == "wheat flour":
            if any(x in line for x in [
                "wheat-free", "gluten-free",
                "rice flour", "corn flour",
                "almond flour", "coconut flour"
            ]):
                continue

        if ingredient == "milk":
            if any(x in line for x in [
                "coconut milk", "almond milk",
                "soy milk", "milk powder"
            ]):
                continue

        for variant in variants:

            pattern = (
                r"(?<!\w)"
                + re.escape(variant.casefold())
                + r"(?!\w)"
            )

            if re.search(pattern, line):
                return True

    return False


def hybrid_search(query):

    ingredients = list(dict.fromkeys(
        normalize_ingredient(item)
        for item in query.split(",")
        if item.strip()
    ))

    if not ingredients:
        return []

    english_query = ", ".join(ingredients)

    print("Normalized query:", english_query)

    embedding = ollama.embed(
        model="qwen3-embedding:0.6b",
        input=(
            "Instruct: Retrieve recipes using "
            "the available ingredients.\n"
            f"Query: {english_query}"
        )
    ).embeddings

    results = collection.query(
        query_embeddings=embedding,
        n_results=min(50, collection.count())
    )

    ranked = []

    for document, distance in zip(
        results["documents"][0],
        results["distances"][0]
    ):

        recipe = json.loads(document)

        matched = [
            ingredient
            for ingredient in ingredients
            if match_ingredient(
                ingredient,
                recipe["ingredients"]
            )
        ]

        ingredient_score = len(matched) / len(ingredients)

        semantic_score = max(
            0, min(1, 1 - distance)
        )

        final_score = (
            0.7 * ingredient_score
            + 0.3 * semantic_score
        )

        ranked.append({
            "recipe": recipe,
            "matched": matched,
            "ingredient_score": ingredient_score,
            "semantic_score": semantic_score,
            "final_score": final_score
        })

    ranked.sort(
        key=lambda x: x["final_score"],
        reverse=True
    )

    return ranked[:5]

if __name__ == "__main__":

    while True:

        query = input("\nNhập nguyên liệu: ")

        if query.lower() == "exit":
            break

        results = hybrid_search(query)

        for i, result in enumerate(results, start=1):

            recipe = result["recipe"]

            print(f"\n--- Kết quả {i} ---")
            print("Món ăn:", recipe["name"])
            print("Nguyên liệu khớp:", result["matched"])
            print("Final score:", result["final_score"])

            for ingredient in recipe["ingredients"]:
                print("-", ingredient)
