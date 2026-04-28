"""Pydantic schemas for LLM structured outputs across tools."""

from pydantic import BaseModel, Field


# ── Shared building blocks ──────────────────────────────────────────────


class RankedItem(BaseModel):
    index: int = Field(description="1-based index from the candidate list")
    reasoning: str = Field(description="1-2 sentence explanation of relevance")


class ProductSuggestion(BaseModel):
    product_name: str = Field(description="Exact product name from the catalog")
    reason: str = Field(description="Why this is a good alternative")


class SubstitutionSuggestion(BaseModel):
    original_ingredient: str = Field(description="The ingredient to substitute")
    substitute: str = Field(description="The suggested substitute")
    notes: str = Field(description="How the substitution affects the dish")


class UseCaseRecommendation(BaseModel):
    use_case: str = Field(description="Scenario (e.g., 'budget cooking', 'meal prep')")
    product_name: str = Field(description="Best product for this use case")
    reason: str = Field(description="Why this product fits")


# ── 1. search_recipes ───────────────────────────────────────────────────


class RecipeRerankResult(BaseModel):
    ranked_indices: list[int] = Field(
        description="Recipe numbers ordered by relevance to the search query (1-based)."
    )


# ── 2. get_recipe_details ──────────────────────────────────────────────


class RecipeDetailsEnrichment(BaseModel):
    cooking_tips: list[str] = Field(
        description="3-5 practical cooking tips specific to this recipe"
    )
    substitution_suggestions: list[SubstitutionSuggestion] = Field(
        description="Substitutions for hard-to-find or dietary-sensitive ingredients"
    )
    nutritional_highlights: str = Field(
        description="2-3 sentence summary of the recipe's nutritional profile"
    )


# ── 3. get_review_summary ──────────────────────────────────────────────


class ReviewSummaryEnrichment(BaseModel):
    overall_assessment: str = Field(
        description="2-3 sentence synthesis of review sentiment, quality, and value"
    )
    key_themes: list[str] = Field(
        description="3-5 recurring themes across reviews"
    )
    best_for: list[str] = Field(
        description="2-4 buyer profiles or use cases this product suits best"
    )


# ── 4. get_recommendations ─────────────────────────────────────────────


class RecommendationEnrichment(BaseModel):
    ranked_items: list[RankedItem] = Field(
        description="Products reranked by relevance to the recommendation context (1-based indices)"
    )


# ── 5. compare_products ────────────────────────────────────────────────


class ComparisonEnrichment(BaseModel):
    trade_off_narrative: str = Field(
        description="3-5 sentence narrative of key trade-offs between the products"
    )
    use_case_recommendations: list[UseCaseRecommendation] = Field(
        description="3-5 use-case-specific picks"
    )
    overall_winner: str = Field(
        description="Name of the overall best product with brief justification"
    )


# ── 6. cook_with_ingredients ───────────────────────────────────────────


class IngredientSubstitution(BaseModel):
    missing_ingredient: str = Field(description="The missing ingredient")
    substitute_with: str = Field(description="What to use instead")
    impact: str = Field(description="How this affects the dish")


class RecipeFeasibility(BaseModel):
    recipe_name: str = Field(description="Name of the recipe")
    feasibility: str = Field(
        description="One of: 'ready', 'easy_subs', 'partial', 'difficult'"
    )
    feasibility_explanation: str = Field(
        description="1-2 sentence explanation"
    )
    substitution_suggestions: list[IngredientSubstitution] = Field(
        description="Substitution ideas for missing ingredients"
    )


class CookingEnrichment(BaseModel):
    recipe_assessments: list[RecipeFeasibility] = Field(
        description="Feasibility assessment per recipe"
    )


# ── 7. get_personalized_recommendations ────────────────────────────────


class PersonalizedReasoning(BaseModel):
    product_name: str = Field(description="Name of the recommended product")
    why_recommended: str = Field(
        description="1-2 sentence explanation of why this is recommended for this user"
    )
    predicted_use_case: str = Field(
        description="How the user would likely use this product"
    )


class PersonalizedEnrichment(BaseModel):
    product_reasonings: list[PersonalizedReasoning] = Field(
        description="Per-product reasoning"
    )
    overall_theme: str = Field(
        description="1-2 sentence summary of the recommendation theme"
    )


# ── 8. get_nutrition_analysis ──────────────────────────────────────────


class DietarySuitability(BaseModel):
    diet: str = Field(description="Diet name (e.g., 'keto', 'Mediterranean', 'low-sodium')")
    suitable: bool = Field(description="Whether the product fits this diet")
    note: str = Field(description="Brief explanation")


class NutritionEnrichment(BaseModel):
    health_assessment: str = Field(
        description="2-3 sentence holistic health assessment beyond simple thresholds"
    )
    dietary_suitability: list[DietarySuitability] = Field(
        description="How well this product fits 4-6 common dietary patterns"
    )
    comparison_context: str = Field(
        description="1-2 sentences putting nutritional values in context (e.g., '% of daily needs', 'vs category average')"
    )


# ── 9. lookup_policy (RAG) ────────────────────────────────────────────


class PolicyAnswer(BaseModel):
    answer: str = Field(
        description="Direct, helpful answer to the customer's policy question"
    )
    source_policies: list[str] = Field(
        description="Which policy areas were referenced (e.g., 'Returns & Refunds', 'Delivery & Shipping')"
    )
    confidence: str = Field(
        description="One of: 'high', 'medium', 'low' — how well the retrieved policy chunks answer the question"
    )
