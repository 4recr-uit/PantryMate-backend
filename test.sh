python3 - <<'PY'
from pathlib import Path
from datetime import datetime
import shutil

files = [
    Path("main.py"),
    Path("services/optimized_rag.py"),
    Path("services/recipe_personalizer.py")
]

sources = {
    path: path.read_text(encoding="utf-8")
    for path in files
}


def replace(source, old, new):
    if old not in source:
        raise ValueError(
            f"Cannot find expected code:\n{old}"
        )

    return source.replace(old, new, 1)


# ====================================
# 1. MAIN.PY
# ====================================

path = files[0]
code = sources[path]

code = replace(
    code,
    "from threading import BoundedSemaphore",
    "from threading import BoundedSemaphore\n"
    "from typing import Literal"
)

code = replace(
    code,
    "    useAI: bool = False",
    '    useAI: bool = False\n\n'
    '    language: Literal["vi", "en"] = "vi"'
)

code = replace(
    code,
    "        result = suggest_recipes(inventory)",
    """        result = suggest_recipes(
            inventory,
            language=request.language
        )"""
)

code = replace(
    code,
    """            result = personalize_recipes(
                result,
                inventory
            )""",
    """            result = personalize_recipes(
                result,
                inventory,
                language=request.language
            )"""
)

code = replace(
    code,
    '            "useAI": request.useAI,',
    '            "useAI": request.useAI,\n\n'
    '            "language": request.language,'
)

sources[path] = code


# ====================================
# 2. OPTIMIZED_RAG.PY
# ====================================

path = files[1]
code = sources[path]

code = replace(
    code,
    "def suggest_recipes(inventory):",
    """def suggest_recipes(inventory, language="vi"):

    if language not in ("vi", "en"):
        raise ValueError("Unsupported recipe language")"""
)

code = replace(
    code,
    "    if TRANSLATION_FILE.exists():",
    '    if language == "vi" and TRANSLATION_FILE.exists():'
)

code = replace(
    code,
    """    # =============================
    # 3. NORMALIZE QUERY""",
    """    # ===================================
    # APPLY REQUEST LANGUAGE
    # ===================================

    if language == "en":

        for recipe in recipes:

            recipe["language"] = "en"
            recipe["nameVi"] = None
            recipe["stepsVi"] = None

            for ingredient in recipe["ingredients"]:
                ingredient["nameVi"] = None

    print("Requested language:", language)

    # =============================
    # 3. NORMALIZE QUERY"""
)

code = replace(
    code,
    "        # Công thức chưa được kiểm tra cần người dùng xác nhận",
    """        recipe_language = recipe.get("language", "en")

        sufficient = matching["summary"]["sufficientIngredients"]
        total = matching["summary"]["totalIngredients"]

        if recipe_language == "en":

            description = (
                f"You have sufficient quantities of "
                f"{sufficient}/{total} required ingredients."
            )

        else:

            description = (
                f"Món ăn có {sufficient}/{total} "
                f"nguyên liệu đủ số lượng."
            )

        # Công thức chưa được kiểm tra cần người dùng xác nhận"""
)

code = replace(
    code,
    """            "language": recipe.get(
                "language",
                "en"
            ),

            "description": (
                f"Món ăn có "
                f"{matching['summary']['sufficientIngredients']}"
                f"/{matching['summary']['totalIngredients']} "
                f"nguyên liệu đủ số lượng."
            ),""",
    """            "language": recipe_language,

            "description": description,"""
)

sources[path] = code


# ====================================
# 3. RECIPE_PERSONALIZER.PY
# ====================================

path = files[2]
code = sources[path]

code = replace(
    code,
    "def personalize_recipes(result, inventory):",
    """def personalize_recipes(result, inventory, language="vi"):

    if language not in ("vi", "en"):
        raise ValueError("Unsupported recipe language")

    target_language = (
        "English"
        if language == "en"
        else "Vietnamese"
    )"""
)

code = replace(
    code,
    '        f"recipe_{i}": "Lý do đề xuất ngắn gọn"',
    """        f"recipe_{i}": (
            "Short recommendation reason"
            if language == "en"
            else "Lý do đề xuất ngắn gọn"
        )"""
)

prompt_start = code.index('    prompt = f"""')
prompt_end = code.index(
    "    start = time.monotonic()",
    prompt_start
)

new_prompt = '''    prompt = f"""
Recipe data:

{json.dumps(context, ensure_ascii=False)}

Write one short sentence explaining each recipe recommendation.

Requirements:

- Write every reason in {target_language}.
- Prioritize ingredients nearing expiration.
- Do not invent information.
- Do not modify the recipe.
- Maximum 20 words per reason.
- Use exactly the key provided for each recipe.
- Do not return an array or recipeIndex.
- Return only JSON.

Format:

{json.dumps(expected_format, ensure_ascii=False)}
"""

'''

code = (
    code[:prompt_start]
    + new_prompt
    + code[prompt_end:]
)

code = replace(
    code,
    """                        "Bạn là trợ lý PantryMate. "
                        "Trả lời ngắn gọn, đúng dữ liệu "
                        "và đúng JSON Schema." """.rstrip(),
    """                        "You are PantryMate's assistant. "
                        f"Respond only in {target_language}. "
                        "Use only the provided data. "
                        "Keep reasons concise and follow the JSON schema." """
)

sources[path] = code


# ====================================
# 4. VALIDATE ALL FILES
# ====================================

for path, code in sources.items():

    compile(code, str(path), "exec")

    print("Syntax valid:", path)


# ====================================
# 5. BACKUP ORIGINAL FILES
# ====================================

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

backup_dir = Path("backups") / f"before_bilingual_{timestamp}"

for path in files:

    backup_path = backup_dir / path

    backup_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copy2(path, backup_path)


# ====================================
# 6. SAVE UPDATED FILES
# ====================================

for path, code in sources.items():

    temp = path.with_suffix(".tmp")

    temp.write_text(code, encoding="utf-8")

    temp.replace(path)

    print("Updated:", path)


print("\n========== UPDATE COMPLETE ==========")
print("Files updated:", len(files))
print("Backup:", backup_dir)
print("Supported languages: vi, en")
print("Default language: vi")
print("Maximum recipes: 3")
PY
