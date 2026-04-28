"""LLM enrichment functions for tools. Each takes a dict, adds LLM fields, returns it."""

import logging

from backend.app.llm.client import get_llm
from backend.app.services.llm_schemas import (
    RecipeRerankResult,
    RecipeDetailsEnrichment,
    ReviewSummaryEnrichment,
    RecommendationEnrichment,
    ComparisonEnrichment,
    CookingEnrichment,
    PersonalizedEnrichment,
    NutritionEnrichment,
)

logger = logging.getLogger(__name__)


def _invoke_structured(schema_class, prompt: str):
    """Invoke LLM with structured output. Returns schema instance."""
    llm = get_llm()
    return (
        llm.with_structured_output(schema_class)
        .with_config({"tags": ["internal_llm"]})
        .invoke(prompt)
    )


def _fuzzy_name_lookup(llm_name: str, name_map: dict[str, object]) -> object | None:
    """Match an LLM-returned name to the closest key in name_map."""
    if llm_name in name_map:
        return name_map[llm_name]
    llm_lower = llm_name.lower()
    for key, val in name_map.items():
        if llm_lower in key.lower() or key.lower() in llm_lower:
            return val
    return None


# ── 1. search_recipes ───────────────────────────────────────────────────


def enrich_search_recipes(data: dict, query: str) -> dict:
    recipes = data.get("recipes", [])
    if not query or len(recipes) <= 1:
        return data

    try:
        numbered = []
        for i, r in enumerate(recipes):
            tags = r.get("tags", [])
            if isinstance(tags, list):
                tags = ", ".join(tags)
            numbered.append(
                f"{i + 1}. {r['name']} ({r.get('cuisine', '')}, {r.get('difficulty', '')}) "
                f"- {r.get('description', '')} | tags: {tags}"
            )

        prompt = (
            f'A shopper searched for recipes: "{query}"\n\n'
            f"Candidate recipes:\n" + "\n".join(numbered) +
            f"\n\nRank the top {len(recipes)} most relevant recipes. "
            "Consider semantic relevance, not just keyword overlap."
        )

        result: RecipeRerankResult = _invoke_structured(RecipeRerankResult, prompt)
        reranked = []
        seen = set()
        for idx in result.ranked_indices:
            i = idx - 1
            if 0 <= i < len(recipes) and i not in seen:
                reranked.append(recipes[i])
                seen.add(i)
        for i, r in enumerate(recipes):
            if i not in seen:
                reranked.append(r)
        data["recipes"] = reranked
    except Exception as e:
        logger.warning("enrich_search_recipes failed: %s", e)

    return data


# ── 2. get_recipe_details ──────────────────────────────────────────────


def enrich_recipe_details(data: dict) -> dict:
    recipe = data.get("recipe")
    if not recipe:
        return data

    try:
        ingredients_str = "\n".join(
            f"- {ing['name']} ({ing['quantity']} {ing['unit']})"
            + (" [not in catalog]" if not ing.get("in_catalog") else "")
            for ing in recipe.get("ingredients", [])
        )
        instructions_str = "\n".join(recipe.get("instructions", []))

        prompt = (
            f"Recipe: {recipe['name']}\n"
            f"Cuisine: {recipe.get('cuisine', '')}, Difficulty: {recipe.get('difficulty', '')}\n"
            f"Servings: {recipe.get('servings', 4)}, Time: {recipe.get('total_time_min', 0)} min\n\n"
            f"Ingredients:\n{ingredients_str}\n\n"
            f"Instructions:\n{instructions_str}\n\n"
            "Provide cooking tips for this specific recipe, substitution suggestions "
            "(especially for items marked [not in catalog] or for common dietary needs), "
            "and a nutritional highlights summary."
        )

        result: RecipeDetailsEnrichment = _invoke_structured(RecipeDetailsEnrichment, prompt)
        recipe["cooking_tips"] = result.cooking_tips
        recipe["substitution_suggestions"] = [s.model_dump() for s in result.substitution_suggestions]
        recipe["nutritional_highlights"] = result.nutritional_highlights
    except Exception as e:
        logger.warning("enrich_recipe_details failed: %s", e)

    return data


# ── 3. get_review_summary ──────────────────────────────────────────────


def enrich_review_summary(data: dict) -> dict:
    if not data.get("total_reviews"):
        return data

    try:
        prompt = (
            f"Product: {data['product_name']}\n"
            f"Average rating: {data['average_rating']}/5 from {data['total_reviews']} reviews\n"
            f"Rating distribution: {data.get('rating_distribution', {})}\n"
            f"Pros mentioned: {', '.join(data.get('pros', []))}\n"
            f"Cons mentioned: {', '.join(data.get('cons', []))}\n"
            f"Computed sentiment: {data.get('sentiment', 'mixed')}\n\n"
            "Synthesize an overall assessment, identify key recurring themes, "
            "and determine what buyer profiles or use cases this product is best for."
        )

        result: ReviewSummaryEnrichment = _invoke_structured(ReviewSummaryEnrichment, prompt)
        data["overall_assessment"] = result.overall_assessment
        data["key_themes"] = result.key_themes
        data["best_for"] = result.best_for
    except Exception as e:
        logger.warning("enrich_review_summary failed: %s", e)

    return data


# ── 4. get_recommendations ─────────────────────────────────────────────


def enrich_recommendations(
    data: dict,
    context: str,
    recommendation_type: str,
    ref_product_name: str | None,
) -> dict:
    products = data.get("products", [])
    if len(products) <= 1:
        return data

    try:
        numbered = []
        for i, p in enumerate(products):
            tags = p.get("tags", [])
            if isinstance(tags, list):
                tags = ", ".join(tags)
            numbered.append(
                f"{i + 1}. {p['name']} ({p.get('brand', '')}) - ${p.get('price', 0)} | "
                f"health: {p.get('health_score', 'N/A')} | tags: {tags}"
            )

        ref_str = f"Reference product: {ref_product_name}\n" if ref_product_name else ""
        prompt = (
            f"Context: {context}\n"
            f"Recommendation type: {recommendation_type}\n"
            f"{ref_str}\n"
            f"Candidate products:\n" + "\n".join(numbered) +
            "\n\nRerank these products by how well they match the recommendation context. "
            "For each, provide a 1-2 sentence reasoning."
        )

        result: RecommendationEnrichment = _invoke_structured(RecommendationEnrichment, prompt)

        # Build reason lookup and reorder
        reason_by_idx = {item.index - 1: item.reasoning for item in result.ranked_items}
        reranked = []
        seen = set()
        for item in result.ranked_items:
            i = item.index - 1
            if 0 <= i < len(products) and i not in seen:
                products[i]["recommendation_reason"] = item.reasoning
                reranked.append(products[i])
                seen.add(i)
        for i, p in enumerate(products):
            if i not in seen:
                reranked.append(p)
        data["products"] = reranked
    except Exception as e:
        logger.warning("enrich_recommendations failed: %s", e)

    return data


# ── 5. compare_products ────────────────────────────────────────────────


def enrich_product_comparison(data: dict) -> dict:
    products = data.get("products", [])
    if len(products) < 2:
        return data

    try:
        product_lines = []
        for p in products:
            tags = p.get("tags", [])
            if isinstance(tags, list):
                tags = ", ".join(tags)
            product_lines.append(
                f"- {p['name']} ({p.get('brand', '')}): ${p.get('price', 0)}/{p.get('unit', 'each')} | "
                f"health: {p.get('health_score', 'N/A')}/100 | rating: {p.get('average_rating', 'N/A')}/5 "
                f"({p.get('review_count', 0)} reviews) | "
                f"cal: {p.get('calories_per_serving', 'N/A')}, protein: {p.get('protein_g', 'N/A')}g, "
                f"fat: {p.get('fat_g', 'N/A')}g | tags: {tags}"
            )

        prompt = (
            "Compare these products:\n" + "\n".join(product_lines) +
            f"\n\nExisting picks — Best value: {data.get('best_value', '')}, "
            f"Healthiest: {data.get('healthiest', '')}, "
            f"Highest rated: {data.get('highest_rated', '')}\n\n"
            "Provide a trade-off narrative, use-case-specific recommendations, "
            "and an overall winner with justification."
        )

        result: ComparisonEnrichment = _invoke_structured(ComparisonEnrichment, prompt)
        data["trade_off_narrative"] = result.trade_off_narrative
        data["use_case_recommendations"] = [r.model_dump() for r in result.use_case_recommendations]
        data["overall_winner"] = result.overall_winner
    except Exception as e:
        logger.warning("enrich_product_comparison failed: %s", e)

    return data


# ── 6. cook_with_ingredients ───────────────────────────────────────────


def enrich_cook_with_ingredients(data: dict, available_ingredients: list[str]) -> dict:
    recipes = data.get("recipes", [])
    if not recipes:
        return data

    try:
        recipe_lines = []
        for r in recipes:
            missing = ", ".join(m["name"] for m in r.get("missing_ingredients", []))
            recipe_lines.append(
                f"- {r['name']} ({r.get('cuisine', '')}, {r.get('difficulty', '')}, "
                f"{r.get('total_time_min', 0)} min) | "
                f"match: {r.get('match_pct', 0)}% | missing: {missing or 'none'}"
            )

        prompt = (
            f"Available ingredients: {', '.join(available_ingredients)}\n\n"
            f"Recipes:\n" + "\n".join(recipe_lines) +
            "\n\nFor each recipe, assess feasibility ('ready', 'easy_subs', 'partial', 'difficult') "
            "and suggest substitutions for missing ingredients using the available ingredients "
            "or common pantry staples."
        )

        result: CookingEnrichment = _invoke_structured(CookingEnrichment, prompt)

        # Merge assessments into recipe dicts by name (fuzzy)
        assess_by_name = {a.recipe_name: a for a in result.recipe_assessments}
        for r in recipes:
            assessment = _fuzzy_name_lookup(r["name"], assess_by_name)
            if assessment:
                r["feasibility"] = assessment.feasibility
                r["feasibility_explanation"] = assessment.feasibility_explanation
                r["substitution_suggestions"] = [s.model_dump() for s in assessment.substitution_suggestions]
    except Exception as e:
        logger.warning("enrich_cook_with_ingredients failed: %s", e)

    return data


# ── 7. get_personalized_recommendations ────────────────────────────────


def enrich_personalized_recommendations(
    data: dict,
    context: str,
    user_prefs: dict | None,
    history_summary: str,
) -> dict:
    products = data.get("products", [])
    if not products:
        return data

    try:
        product_lines = []
        for p in products:
            tags = p.get("tags", [])
            if isinstance(tags, list):
                tags = ", ".join(tags)
            product_lines.append(
                f"- {p['name']} ({p.get('brand', '')}) - ${p.get('price', 0)} | "
                f"health: {p.get('health_score', 'N/A')} | tags: {tags}"
            )

        prefs_str = ""
        if user_prefs:
            prefs_str = (
                f"Dietary restrictions: {user_prefs.get('dietary_restrictions', 'none')}\n"
                f"Allergens: {user_prefs.get('allergens', 'none')}\n"
                f"Favorite cuisines: {user_prefs.get('favorite_cuisines', 'none')}\n"
                f"Household size: {user_prefs.get('household_size', 'unknown')}\n"
                f"Budget: {user_prefs.get('budget_preference', 'moderate')}\n"
            )

        prompt = (
            f"User profile:\n{prefs_str}"
            f"Purchase history: {history_summary}\n"
            + (f"Current context: {context}\n" if context else "") +
            f"\nRecommended products:\n" + "\n".join(product_lines) +
            "\n\nFor each product, explain WHY it's recommended for this specific user "
            "and predict how they'd use it. Also provide an overall recommendation theme."
        )

        result: PersonalizedEnrichment = _invoke_structured(PersonalizedEnrichment, prompt)

        # Merge per-product reasoning (fuzzy name match)
        reason_by_name = {r.product_name: r for r in result.product_reasonings}
        for p in products:
            pr = _fuzzy_name_lookup(p["name"], reason_by_name)
            if pr:
                p["why_recommended"] = pr.why_recommended
                p["predicted_use_case"] = pr.predicted_use_case

        data["reasoning"] = result.overall_theme
    except Exception as e:
        logger.warning("enrich_personalized_recommendations failed: %s", e)

    return data


# ── 8. get_nutrition_analysis ──────────────────────────────────────────


def enrich_nutrition_analysis(data: dict) -> dict:
    products = data.get("products", [])
    if not products:
        return data

    try:
        for p in products:
            prompt = (
                f"Product: {p['name']}\n"
                f"Calories: {p.get('calories', 'N/A')} | Protein: {p.get('protein_g', 'N/A')}g | "
                f"Fat: {p.get('fat_g', 'N/A')}g | Carbs: {p.get('carbs_g', 'N/A')}g | "
                f"Fiber: {p.get('fiber_g', 'N/A')}g | Sugar: {p.get('sugar_g', 'N/A')}g | "
                f"Sodium: {p.get('sodium_mg', 'N/A')}mg\n"
                f"Health score: {p.get('health_score', 'N/A')}/100\n"
                f"Threshold verdict: {p.get('verdict', '')}\n\n"
                "Provide a holistic health assessment beyond simple thresholds, "
                "assess suitability for 4-6 common diets (keto, Mediterranean, low-sodium, high-protein, vegan, diabetic-friendly), "
                "and put the nutritional values in context (% daily needs, comparison to similar foods)."
            )

            result: NutritionEnrichment = _invoke_structured(NutritionEnrichment, prompt)
            p["health_assessment"] = result.health_assessment
            p["dietary_suitability"] = [d.model_dump() for d in result.dietary_suitability]
            p["comparison_context"] = result.comparison_context
    except Exception as e:
        logger.warning("enrich_nutrition_analysis failed: %s", e)

    return data
