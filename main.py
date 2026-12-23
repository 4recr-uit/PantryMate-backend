import time
import logging

from threading import BoundedSemaphore
from typing import Literal, Annotated
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, FiniteFloat, StringConstraints
from services.optimized_rag import TOP_K, suggest_recipes
from services.recipe_personalizer import personalize_recipes


# ====================================
# APP CONFIGURATION
# ====================================

app = FastAPI(
    title="PantryMate AI API",
    description="Recipe recommendation using RAG",
    version="1.0.0"
)

logger = logging.getLogger(__name__)

# VM chỉ có 2 vCPU nên xử lý một request AI một lúc
request_slots = BoundedSemaphore(1)


# ====================================
# REQUEST MODELS
# ====================================

class InventoryIngredient(BaseModel):

    name: str = Field(
        min_length=1,
        max_length=100
    )

    quantity: FiniteFloat = Field(ge=0)

    unit: str = Field(
        min_length=1,
        max_length=32
    )

    daysUntilExpiry: int


class RecipeSuggestRequest(BaseModel):

    ingredients: list[InventoryIngredient] = Field(
        min_length=1,
        max_length=100
    )

    limit: int = Field(default=TOP_K, ge=1, le=20)
    previousRecipeIds: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
    ] = Field(default_factory=list, max_length=100)

    useAI: bool = False

    language: Literal["vi", "en"] = "vi"

    excludedIngredients: list[
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True,
                min_length=1,
                max_length=100
            )
        ]
    ] = Field(
        default_factory=list,
        max_length=100
    )


# ====================================
# HEALTH CHECK
# ====================================

@app.get("/")
def root():

    return {
        "service": "PantryMate AI API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ====================================
# RECIPE SUGGESTION ENDPOINT
# ====================================

@app.post("/api/recipes/suggest")
def suggest(request: RecipeSuggestRequest):

    # Tránh nhiều request inference chạy đồng thời
    if not request_slots.acquire(blocking=False):

        raise HTTPException(
            status_code=429,
            detail="Server is busy. Please try again."
        )

    start = time.monotonic()

    try:

        inventory = [
            item.model_dump()
            for item in request.ingredients
        ]

        # Retrieval + Ranking
        result = suggest_recipes(
            inventory,
            language=request.language,
            excluded_ingredients=request.excludedIngredients,
            limit=request.limit,
            previous_recipe_ids=request.previousRecipeIds
        )

        # AI Personalization là tùy chọn
        if request.useAI:

            result = personalize_recipes(
                result,
                inventory,
                language=request.language
            )

        response_time = (
            time.monotonic() - start
        )

        return {
            "success": True,

            "totalRecipes": len(
                result["recipes"]
            ),

            "useAI": request.useAI,

            "language": request.language,

            "responseTime": round(
                response_time,
                2
            ),

            "excludedIngredients": request.excludedIngredients,

            "recipes": result["recipes"]
        }

    except Exception:

        logger.exception(
            "Failed to suggest recipes"
        )

        raise HTTPException(
            status_code=503,
            detail="Recipe service temporarily unavailable"
        )

    finally:

        request_slots.release()
