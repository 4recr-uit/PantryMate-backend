import json
from pathlib import Path

import chromadb
import ollama

BASE_DIR = Path(__file__).resolve().parent.parent

client = chromadb.PersistentClient(
    path=str(BASE_DIR / "data/chroma_db")
)

collection = client.get_collection(
    name="pantrymate_recipes",
    embedding_function=None
)

while True:

    query = input("\nNhập nguyên liệu: ")

    if query.lower() == "exit":
        break

    text = (
        "Instruct: Retrieve relevant recipes "
        "using the available ingredients.\n"
        f"Query: {query}"
    )

    response = ollama.embed(
        model="qwen3-embedding:0.6b",
        input=text
    )

    results = collection.query(
        query_embeddings=response.embeddings,
        n_results=5
    )

    for i, document in enumerate(
        results["documents"][0]
    ):

        recipe = json.loads(document)
        distance = results["distances"][0][i]

        print(f"\n--- Kết quả {i + 1} ---")
        print("Món ăn:", recipe["name"])
        print("Distance:", round(distance, 4))
        print("Nguyên liệu:")

        for ingredient in recipe["ingredients"]:
            print("-", ingredient)
