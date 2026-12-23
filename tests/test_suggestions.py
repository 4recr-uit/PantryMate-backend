import contextlib
import importlib
import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


class SuggestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Only external vector/embedding services are mocked; ranking and
        # ingredient matching run against the real, unchanged recipe catalog.
        cls.collection = Mock()
        cls.external = patch.dict(sys.modules, {
            "chromadb": SimpleNamespace(PersistentClient=Mock(return_value=SimpleNamespace(
                get_collection=Mock(return_value=cls.collection)))),
            "ollama": SimpleNamespace(embed=Mock(return_value=SimpleNamespace(embeddings=[[0.1]]))),
        })
        cls.external.start()
        cls.rag = importlib.import_module("services.optimized_rag")
        cls.ranker = importlib.import_module("services.recipe_ranker")
        cls.catalog = json.loads(cls.rag.DATA_FILE.read_text(encoding="utf-8"))
        ids = [recipe["id"] for recipe in cls.catalog]
        cls.collection.count.return_value = len(ids)
        cls.collection.query.side_effect = lambda **kw: {
            "ids": [ids[:kw["n_results"]]],
            "distances": [[0.5] * min(kw["n_results"], len(ids))],
        }
        cls.inventory = [
            {"name": name, "quantity": amount, "unit": unit, "daysUntilExpiry": days}
            for name, amount, unit, days in [
                ("Onion", 3, "piece", 7), ("Tomato", 6, "piece", 8),
                ("Chicken breast", 500, "g", 8), ("Beef", 300, "g", 8),
                ("Pork", 500, "g", 8), ("Shrimp", 300, "g", 8),
                ("Rice", 1, "kg", 8), ("Egg", 6, "piece", 8),
                ("Milk", 1000, "ml", 8), ("Butter", 50, "g", 8),
                ("Soy sauce", 200, "ml", 8), ("Broccoli", 300, "g", 8),
                ("Tofu", 400, "g", 8), ("Carrot", 300, "g", 8),
                ("Olive oil", 300, "ml", 8), ("Wheat flour", 500, "g", 8),
            ]
        ]

    @classmethod
    def tearDownClass(cls):
        cls.external.stop()

    def suggest(self, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.rag.suggest_recipes(self.inventory, language="en", **kwargs)["recipes"]

    def test_default_returns_three_unique_recipes(self):
        recipes = self.suggest()
        self.assertEqual(3, len(recipes))
        self.assertEqual(3, len({r["sourceRecipeId"] for r in recipes}))
        self.assertTrue(all(r["steps"] and r["ingredients"] for r in recipes))
        self.assertIn("onion", recipes[0]["matchedInventoryNames"])
        self.assertGreater(len({n for r in recipes for n in r["matchedInventoryNames"]}), 3)

    def test_rotation_and_fallback(self):
        previous = [r["sourceRecipeId"] for r in self.suggest()]
        next_ids = [r["sourceRecipeId"] for r in self.suggest(previous_recipe_ids=previous)]
        self.assertEqual(3, len(next_ids))
        self.assertTrue(set(previous).isdisjoint(next_ids))
        all_ids = [r["id"] for r in self.catalog]
        self.assertEqual(3, len(self.suggest(previous_recipe_ids=all_ids)))

    def test_expiry_helps_comparable_recipes_without_overriding_pantry_fit(self):
        inventory = [
            {"name": name, "quantity": 1, "unit": "piece", "daysUntilExpiry": days}
            for name, days in [("onion", 1), ("tomato", 10), ("carrot", 10)]
        ]

        def candidate(key, names):
            recipe = {"id": key, "nameEn": key, "ingredients": [
                {"nameEn": name, "quantity": 1, "unit": "piece"} for name in names
            ]}
            item = self.ranker.rank_recipe(recipe, inventory, 0.5)
            item["expiryPriority"] = self.rag.expiry_priority(item, {"onion": 1})
            return item

        poor = candidate("poor", ["onion", "apple", "pear", "potato", "lemon"])
        ready = candidate("ready", ["tomato", "carrot"])
        urgent = candidate("urgent", ["onion", "carrot"])
        select = self.ranker.select_diverse_recipes
        self.assertEqual(4, len(poor["matching"]["missingIngredients"]))
        self.assertIs(select([poor, ready], limit=1)[0], ready)
        self.assertIs(select([ready, urgent], limit=1)[0], urgent)
        self.assertIs(select([poor, urgent], limit=1)[0], urgent)

    def test_reserved_slot_survives_high_scores_and_rotation(self):
        def dish(key, score, urgency=0, missing=0):
            return {
                "recipe": {"id": key},
                "expiryPriority": (bool(urgency), urgency),
                "matching": {"missingIngredients": ["x"] * missing},
                "scores": {"finalScore": score, "ingredientScore": 0.6},
            }

        regular = [dish(str(i), 0.95) for i in range(4)]
        poor = dish("poor", 0.3, 8, 6)
        good = dish("good", 0.25, 7, 1)
        alternate = dish("alternate", 0.2, 6, 2)
        pool = regular + [poor, good, alternate]
        select = self.rag.select_suggestions
        first = select(pool, set(), 3)
        self.assertIs(first[0], good)
        self.assertEqual(3, len({r["recipe"]["id"] for r in first}))
        self.assertIs(select(pool, {"good"}, 3)[0], alternate)
        self.assertIs(select(regular + [good], {"good"}, 3)[0], good)
        self.assertEqual([poor], select(regular + [poor], set(), 1))
        self.assertEqual(3, len(select(regular, set(), 3)))

    def test_alert_window_precedes_score_and_rotation(self):
        def dish(name, score, days):
            ingredient = {"canonicalName": name, "status": "sufficient"}
            item = {"recipe": {"id": name}, "scores": {"finalScore": score, "ingredientScore": 0.8},
                    "matching": {"ingredients": [ingredient], "missingIngredients": []}}
            item["expiryPriority"] = self.rag.expiry_priority(item, {name: days})
            return item

        later = dish("lemon", 0.99, 4)
        soon = dish("soy sauce", 0.1, 3)
        self.assertIs(self.rag.select_suggestions([later, soon], {"soy sauce"}, 1)[0], soon)
        self.assertIs(self.rag.select_suggestions([later], set(), 1)[0], later)

    def test_cucumber_and_soy_sauce_with_many_five_day_items(self):
        names = ("cucumber, soy sauce, onion, tomato, cheese, olive oil, lemon, wheat flour, oil, "
                 "chicken breast, rice, milk, butter, eggs, beef, pork, shrimp, carrot, pasta, mushroom, "
                 "broccoli, salmon, tofu, cabbage, bell pepper, zucchini, ginger, vinegar, honey, black pepper")
        self.inventory = [
            {"name": name, "quantity": 200 if i == 1 else 5, "unit": "ml" if i == 1 else "piece",
             "daysUntilExpiry": (1, 2)[i] if i < 2 else 5}
            for i, name in enumerate(names.split(", "))
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            dishes = self.rag.suggest_recipes(self.inventory, language="vi")["recipes"]
        self.assertEqual(3, len(dishes))
        self.assertTrue({"cucumber", "soy sauce"}.intersection(dishes[0]["matchedInventoryNames"]))

    def test_unverified_exact_match_but_not_substitution(self):
        ingredient = {"canonicalName": "potato", "status": "incompatible_unit"}
        item = {"matching": {"ingredients": [ingredient]}}
        self.assertEqual((False, 7), self.rag.expiry_priority(item, {"potato": 1}))
        ingredient.update(status="unknown_quantity", reviewReason="possible_substitution")
        self.assertEqual((False, 0), self.rag.expiry_priority(item, {"potato": 1}))

    def test_requested_limits(self):
        for limit in (1, 5, 20):
            with self.subTest(limit=limit):
                self.assertEqual(limit, len(self.suggest(limit=limit)))

    def test_invalid_limits(self):
        for limit in (0, 21, True, 1.5):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.suggest(limit=limit)

    def test_exclusions_still_apply(self):
        recipes = self.suggest(excluded_ingredients=["onion"])
        self.assertEqual(3, len(recipes))
        self.assertTrue(all("onion" not in r["matchedInventoryNames"] for r in recipes))

    def test_empty_inventory_does_not_fill_with_unrelated_recipes(self):
        self.assertEqual({"recipes": []}, self.rag.suggest_recipes([], language="en"))

    def test_diversity_accounts_for_priority_recipe_and_deduplicates(self):
        def item(id, matched):
            return {"recipe": {"id": id, "category": "main"},
                    "scores": {"finalScore": 0.5}, "matchedInventoryNames": [matched]}
        priority = item("priority", "onion")
        onion = item("onion", "onion")
        beef = item("beef", "beef")
        selected = self.ranker.select_diverse_recipes(
            [priority, onion, beef, beef], limit=3, seed=[priority])
        self.assertEqual(["beef", "onion"], [r["recipe"]["id"] for r in selected])


if __name__ == "__main__":
    unittest.main()
