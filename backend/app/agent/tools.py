import json
from datetime import datetime
from typing import Annotated

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from sqlmodel import Session, select

from backend.app.data.database import get_engine
from backend.app.data.models import (
    Product,
    Category,
    Review,
    Recipe,
    RecipeIngredient,
    ShoppingList,
    ShoppingListItem,
    Cart,
    CartItem,
    UserPreference,
    PurchaseHistory,
)
from backend.app.services.search import (
    fuzzy_match_product,
    search_products_query,
    fuzzy_match_recipe,
)
from backend.app.services.llm_enrich import (
    enrich_search_recipes,
    enrich_recipe_details,
    enrich_review_summary,
    enrich_recommendations,
    enrich_product_comparison,
    enrich_cook_with_ingredients,
    enrich_personalized_recommendations,
    enrich_nutrition_analysis,
)
from backend.app.services.policy_rag import answer_policy_question


def _get_session() -> Session:
    return Session(get_engine())


def _product_to_dict(p: Product, session: Session) -> dict:
    cat = session.get(Category, p.category_id)
    return {
        "id": p.id,
        "name": p.name,
        "brand": p.brand,
        "category": cat.name if cat else "",
        "description": p.description,
        "price": p.price,
        "unit": p.unit,
        "in_stock": p.in_stock,
        "tags": [t.strip() for t in p.tags.split(",") if t.strip()],
        "allergens": [a.strip() for a in p.allergens.split(",") if a.strip()],
        "calories_per_serving": p.calories_per_serving,
        "protein_g": p.protein_g,
        "fat_g": p.fat_g,
        "carbs_g": p.carbs_g,
        "fiber_g": p.fiber_g,
        "sugar_g": p.sugar_g,
        "sodium_mg": p.sodium_mg,
        "health_score": p.health_score,
        "popularity_score": p.popularity_score,
        "image_url": p.image_url,
    }


# --- Tool 1: search_products ---

@tool
def search_products(
    query: str,
    category: str | None = None,
    max_results: int = 10,
    sort_by: str = "relevance",
    tags: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Search the product catalog by keyword, category, tags, or price range.

    Args:
        query: Search keywords (product name, brand, or description).
        category: Filter by category name (e.g. 'Produce', 'Dairy').
        max_results: Maximum number of results to return. Default 10.
        sort_by: Sort order: 'relevance', 'price_low', 'price_high', or 'rating'.
        tags: Comma-separated tags to filter by (e.g. 'organic,vegan').
        min_price: Minimum price filter.
        max_price: Maximum price filter.
    """
    with _get_session() as session:
        results = search_products_query(
            query, category, tags, min_price, max_price, sort_by, max_results, session
        )
        products = [_product_to_dict(p, session) for p in results]
        stock_note = ""
        out_of_stock = [p for p in products if not p["in_stock"]]
        if out_of_stock:
            stock_note = f" ({len(out_of_stock)} out of stock)"

        summary = f"Found {len(products)} products matching '{query}'{stock_note}."
        if not products:
            summary = f"No products found matching '{query}'. Try a different search term."

        return json.dumps({
            "summary": summary,
            "products": products,
            "total_found": len(products),
        })


# --- Tool 2: get_product_details ---

@tool
def get_product_details(
    product_name: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Get full details for a specific product including nutrition and review snapshot.

    Args:
        product_name: Name of the product to look up.
    """
    with _get_session() as session:
        product = fuzzy_match_product(product_name, session)
        if not product:
            return json.dumps({"summary": f"Could not find a product matching '{product_name}'."})

        reviews = session.exec(
            select(Review).where(Review.product_id == product.id)
        ).all()

        avg_rating = sum(r.rating for r in reviews) / len(reviews) if reviews else 0
        top_pros = []
        top_cons = []
        for r in reviews:
            top_pros.extend([p.strip() for p in r.pros.split("|") if p.strip()])
            top_cons.extend([c.strip() for c in r.cons.split("|") if c.strip()])

        product_data = _product_to_dict(product, session)
        review_snapshot = {
            "average_rating": round(avg_rating, 1),
            "review_count": len(reviews),
            "top_pros": list(dict.fromkeys(top_pros))[:3],
            "top_cons": list(dict.fromkeys(top_cons))[:3],
        }

        summary_parts = [f"{product.name} by {product.brand} - ${product.price}/{product.unit}"]
        if not product.in_stock:
            summary_parts.append("**OUT OF STOCK**")
        if reviews:
            summary_parts.append(f"Rated {avg_rating:.1f}/5 ({len(reviews)} reviews)")

        return json.dumps({
            "summary": ". ".join(summary_parts),
            "product": product_data,
            "review_snapshot": review_snapshot,
        })


# --- Tool 3: add_to_cart ---

@tool
def add_to_cart(
    product_name: str,
    quantity: float = 1.0,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Add a product to the shopping cart.

    Args:
        product_name: Name of the product to add.
        quantity: Quantity to add. Default 1.
    """
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        product = fuzzy_match_product(product_name, session)
        if not product:
            return json.dumps({"summary": f"Could not find a product matching '{product_name}'."})

        if not product.in_stock:
            return json.dumps({
                "summary": f"{product.name} is currently out of stock. Try searching for alternatives.",
            })

        cart = session.exec(
            select(Cart).where(Cart.session_id == session_id)
        ).first()
        if not cart:
            cart = Cart(session_id=session_id, created_at=datetime.now().isoformat())
            session.add(cart)
            session.flush()

        existing = session.exec(
            select(CartItem)
            .where(CartItem.cart_id == cart.id, CartItem.product_id == product.id)
        ).first()
        if existing:
            existing.quantity += quantity
        else:
            item = CartItem(
                cart_id=cart.id,
                product_id=product.id,
                quantity=quantity,
                added_via="chat",
            )
            session.add(item)

        session.commit()
        return _build_cart_summary(session, cart)


# --- Tool 4: remove_from_cart ---

@tool
def remove_from_cart(
    product_name: str,
    quantity: float | None = None,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Remove a product from the cart or reduce its quantity.

    Args:
        product_name: Name of the product to remove.
        quantity: Quantity to remove. If not specified, removes the item entirely.
    """
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        cart = session.exec(
            select(Cart).where(Cart.session_id == session_id)
        ).first()
        if not cart:
            return json.dumps({"summary": "Your cart is empty."})

        product = fuzzy_match_product(product_name, session)
        if not product:
            return json.dumps({"summary": f"Could not find '{product_name}' in your cart."})

        item = session.exec(
            select(CartItem)
            .where(CartItem.cart_id == cart.id, CartItem.product_id == product.id)
        ).first()
        if not item:
            return json.dumps({"summary": f"{product.name} is not in your cart."})

        if quantity is None or item.quantity <= quantity:
            session.delete(item)
        else:
            item.quantity -= quantity

        session.commit()
        return _build_cart_summary(session, cart)


# --- Tool 5: view_cart ---

@tool
def view_cart(
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Show the current shopping cart contents and total."""
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        cart = session.exec(
            select(Cart).where(Cart.session_id == session_id)
        ).first()
        if not cart:
            return json.dumps({
                "summary": "Your cart is empty. Start shopping by searching for products!",
                "items": [],
                "total_items": 0,
                "subtotal": 0,
            })
        return _build_cart_summary(session, cart)


def _build_cart_summary(session: Session, cart: Cart) -> str:
    items = session.exec(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    cart_items = []
    subtotal = 0.0
    for ci in items:
        product = session.get(Product, ci.product_id)
        if not product:
            continue
        line_total = product.price * ci.quantity
        subtotal += line_total
        cart_items.append({
            "product_id": product.id,
            "product_name": product.name,
            "quantity": ci.quantity,
            "unit_price": product.price,
            "unit": product.unit,
            "line_total": round(line_total, 2),
        })

    total_items = sum(ci["quantity"] for ci in cart_items)
    if not cart_items:
        summary = "Your cart is empty."
    else:
        summary = f"Cart has {len(cart_items)} products ({total_items:.0f} items), subtotal: ${subtotal:.2f}."

    return json.dumps({
        "summary": summary,
        "items": cart_items,
        "total_items": total_items,
        "subtotal": round(subtotal, 2),
    })


# --- Tool 6: generate_shopping_list ---

@tool
def generate_shopping_list(
    items_description: str,
    list_name: str = "My Shopping List",
    budget_limit: float | None = None,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Create a shopping list from a description of items needed.

    Args:
        items_description: Comma-separated or natural language description of items needed.
        list_name: Name for the shopping list. Default 'My Shopping List'.
        budget_limit: Optional budget limit in dollars.
    """
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        item_names = [i.strip() for i in items_description.replace("\n", ",").split(",") if i.strip()]

        shopping_list = session.exec(
            select(ShoppingList).where(
                ShoppingList.session_id == session_id,
                ShoppingList.status == "draft",
            )
        ).first()
        if not shopping_list:
            shopping_list = ShoppingList(
                session_id=session_id,
                name=list_name,
                status="draft",
                created_at=datetime.now().isoformat(),
                budget_limit=budget_limit,
            )
            session.add(shopping_list)
            session.flush()

        estimated_total = 0.0
        list_items = []
        for item_name in item_names:
            product = fuzzy_match_product(item_name, session)
            cat_name = ""
            est_price = None
            pid = None
            if product:
                cat = session.get(Category, product.category_id)
                cat_name = cat.name if cat else ""
                est_price = product.price
                pid = product.id
                estimated_total += product.price

            existing = session.exec(
                select(ShoppingListItem).where(
                    ShoppingListItem.list_id == shopping_list.id,
                    ShoppingListItem.name == (product.name if product else item_name),
                )
            ).first()
            if existing:
                existing.quantity += 1
                if est_price:
                    existing.estimated_price = est_price * existing.quantity
            else:
                sli = ShoppingListItem(
                    list_id=shopping_list.id,
                    product_id=pid,
                    name=product.name if product else item_name,
                    quantity=1.0,
                    unit=product.unit if product else "",
                    category_name=cat_name,
                    estimated_price=est_price,
                )
                session.add(sli)
                list_items.append(sli)

        session.commit()
        return _build_list_summary(session, shopping_list)


# --- Tool 7: view_shopping_list ---

@tool
def view_shopping_list(
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Show the current shopping list grouped by category."""
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        shopping_list = session.exec(
            select(ShoppingList)
            .where(ShoppingList.session_id == session_id)
            .order_by(ShoppingList.id.desc())
        ).first()
        if not shopping_list:
            return json.dumps({
                "summary": "You don't have a shopping list yet. Ask me to create one!",
                "items": [],
                "estimated_total": 0,
            })
        return _build_list_summary(session, shopping_list)


def _build_list_summary(session: Session, shopping_list: ShoppingList) -> str:
    items = session.exec(
        select(ShoppingListItem).where(ShoppingListItem.list_id == shopping_list.id)
    ).all()

    estimated_total = sum(i.estimated_price or 0 for i in items)
    items_data = []
    for item in items:
        items_data.append({
            "name": item.name,
            "quantity": item.quantity,
            "unit": item.unit,
            "category": item.category_name,
            "estimated_price": item.estimated_price,
            "product_id": item.product_id,
            "checked": item.checked,
        })

    items_data.sort(key=lambda x: x["category"])

    summary = f"Shopping list '{shopping_list.name}' has {len(items)} items, estimated total: ${estimated_total:.2f}."
    if shopping_list.status == "draft":
        summary += " Status: DRAFT — please review and approve."

    return json.dumps({
        "summary": summary,
        "list_id": shopping_list.id,
        "name": shopping_list.name,
        "items": items_data,
        "estimated_total": round(estimated_total, 2),
        "status": shopping_list.status,
        "budget_limit": shopping_list.budget_limit,
    })


# --- Tool 8: search_recipes ---

@tool
def search_recipes(
    query: str = "",
    cuisine: str | None = None,
    max_time_min: int | None = None,
    difficulty: str | None = None,
    tags: str | None = None,
    max_results: int = 5,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Search for recipes by name, cuisine, difficulty, or cooking time.

    Args:
        query: Search keywords for recipe name or description.
        cuisine: Filter by cuisine (e.g. 'Italian', 'Asian', 'Mexican').
        max_time_min: Maximum total cooking time in minutes.
        difficulty: Filter by difficulty: 'easy', 'medium', or 'hard'.
        tags: Comma-separated tags (e.g. 'vegetarian,quick').
        max_results: Maximum results to return. Default 5.
    """
    with _get_session() as session:
        recipes = session.exec(select(Recipe)).all()

        results = recipes
        if query:
            q = query.lower()
            results = [
                r for r in results
                if q in r.name.lower() or q in r.description.lower() or q in r.tags.lower()
            ]

        if cuisine:
            c = cuisine.lower()
            results = [r for r in results if c in r.cuisine.lower()]

        if max_time_min:
            results = [r for r in results if (r.prep_time_min + r.cook_time_min) <= max_time_min]

        if difficulty:
            results = [r for r in results if r.difficulty.lower() == difficulty.lower()]

        if tags:
            tag_list = [t.strip().lower() for t in tags.split(",")]
            results = [
                r for r in results
                if any(tag in r.tags.lower() for tag in tag_list)
            ]

        results = results[:max_results]
        recipes_data = []
        for r in results:
            total_time = r.prep_time_min + r.cook_time_min
            recipes_data.append({
                "id": r.id,
                "name": r.name,
                "description": r.description,
                "cuisine": r.cuisine,
                "difficulty": r.difficulty,
                "total_time_min": total_time,
                "servings": r.servings,
                "tags": [t.strip() for t in r.tags.split(",") if t.strip()],
                "image_url": r.image_url,
            })

        summary = f"Found {len(recipes_data)} recipes"
        if query:
            summary += f" matching '{query}'"
        summary += "."

        result = {"summary": summary, "recipes": recipes_data}
        result = enrich_search_recipes(result, query)
        return json.dumps(result)


# --- Tool 9: get_recipe_details ---

@tool
def get_recipe_details(
    recipe_name: str,
    servings: int | None = None,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Get full recipe details with ingredients, instructions, and cost estimate.

    Args:
        recipe_name: Name of the recipe.
        servings: Number of servings to scale the recipe to. Default uses recipe's original servings.
    """
    with _get_session() as session:
        recipe = fuzzy_match_recipe(recipe_name, session)
        if not recipe:
            return json.dumps({"summary": f"Could not find a recipe matching '{recipe_name}'."})

        ingredients = session.exec(
            select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe.id)
        ).all()

        scale = (servings / recipe.servings) if servings else 1.0
        estimated_cost = 0.0
        ingredients_data = []
        for ing in ingredients:
            qty = ing.quantity * scale
            product = session.get(Product, ing.product_id) if ing.product_id else None
            if product:
                estimated_cost += product.price
            ingredients_data.append({
                "name": ing.name,
                "quantity": round(qty, 2),
                "unit": ing.unit,
                "product_id": ing.product_id,
                "in_catalog": ing.product_id is not None,
                "optional": ing.optional,
            })

        result = {
            "summary": f"{recipe.name} ({recipe.cuisine}, {recipe.difficulty}) - {recipe.prep_time_min + recipe.cook_time_min} min, serves {servings or recipe.servings}. Estimated cost: ${estimated_cost:.2f}.",
            "recipe": {
                "id": recipe.id,
                "name": recipe.name,
                "description": recipe.description,
                "cuisine": recipe.cuisine,
                "difficulty": recipe.difficulty,
                "total_time_min": recipe.prep_time_min + recipe.cook_time_min,
                "servings": servings or recipe.servings,
                "ingredients": ingredients_data,
                "instructions": [s.strip() for s in recipe.instructions.split("\n") if s.strip()],
                "estimated_cost": round(estimated_cost, 2),
                "tags": [t.strip() for t in recipe.tags.split(",") if t.strip()],
                "image_url": recipe.image_url,
            },
        }
        result = enrich_recipe_details(result)
        return json.dumps(result)


# --- Tool 10: recipe_to_shopping_list ---

@tool
def recipe_to_shopping_list(
    recipe_name: str,
    servings: int | None = None,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Add all ingredients from a recipe to the shopping list.

    Args:
        recipe_name: Name of the recipe.
        servings: Number of servings to scale quantities.
    """
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        recipe = fuzzy_match_recipe(recipe_name, session)
        if not recipe:
            return json.dumps({"summary": f"Could not find a recipe matching '{recipe_name}'."})

        ingredients = session.exec(
            select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe.id)
        ).all()

        shopping_list = session.exec(
            select(ShoppingList).where(
                ShoppingList.session_id == session_id,
                ShoppingList.status == "draft",
            )
        ).first()
        if not shopping_list:
            shopping_list = ShoppingList(
                session_id=session_id,
                name=f"List for {recipe.name}",
                status="draft",
                created_at=datetime.now().isoformat(),
            )
            session.add(shopping_list)
            session.flush()

        scale = (servings / recipe.servings) if servings else 1.0
        added_count = 0
        for ing in ingredients:
            qty = ing.quantity * scale
            product = session.get(Product, ing.product_id) if ing.product_id else None
            cat_name = ""
            est_price = None
            if product:
                cat = session.get(Category, product.category_id)
                cat_name = cat.name if cat else ""
                est_price = product.price

            existing = session.exec(
                select(ShoppingListItem).where(
                    ShoppingListItem.list_id == shopping_list.id,
                    ShoppingListItem.name == ing.name,
                )
            ).first()
            if existing:
                existing.quantity += qty
            else:
                sli = ShoppingListItem(
                    list_id=shopping_list.id,
                    product_id=ing.product_id,
                    name=ing.name,
                    quantity=qty,
                    unit=ing.unit,
                    category_name=cat_name,
                    estimated_price=est_price,
                )
                session.add(sli)
                added_count += 1

        session.commit()
        return _build_list_summary(session, shopping_list)


# --- Tool 11: get_review_summary ---

@tool
def get_review_summary(
    product_name: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Get a summary of customer reviews for a product.

    Args:
        product_name: Name of the product to get reviews for.
    """
    with _get_session() as session:
        product = fuzzy_match_product(product_name, session)
        if not product:
            return json.dumps({"summary": f"Could not find a product matching '{product_name}'."})

        reviews = session.exec(
            select(Review).where(Review.product_id == product.id)
        ).all()

        if not reviews:
            return json.dumps({
                "summary": f"No reviews found for {product.name}.",
                "product_name": product.name,
                "average_rating": 0,
                "total_reviews": 0,
            })

        avg = sum(r.rating for r in reviews) / len(reviews)
        dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        all_pros = []
        all_cons = []
        for r in reviews:
            dist[r.rating] += 1
            all_pros.extend([p.strip() for p in r.pros.split("|") if p.strip()])
            all_cons.extend([c.strip() for c in r.cons.split("|") if c.strip()])

        unique_pros = list(dict.fromkeys(all_pros))[:5]
        unique_cons = list(dict.fromkeys(all_cons))[:5]

        if avg >= 4.0:
            sentiment = "positive"
        elif avg < 2.5:
            sentiment = "negative"
        else:
            sentiment = "mixed"

        summary = f"{product.name}: {avg:.1f}/5 average from {len(reviews)} reviews ({sentiment} sentiment)."

        result = {
            "summary": summary,
            "product_name": product.name,
            "average_rating": round(avg, 1),
            "total_reviews": len(reviews),
            "pros": unique_pros,
            "cons": unique_cons,
            "rating_distribution": dist,
            "sentiment": sentiment,
        }
        result = enrich_review_summary(result)
        return json.dumps(result)


# --- Tool 12: get_recommendations ---

@tool
def get_recommendations(
    context: str,
    product_name: str | None = None,
    recommendation_type: str = "similar",
    max_results: int = 5,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Get product recommendations based on context and type.

    Args:
        context: Description of what the user is looking for.
        product_name: Reference product for similarity-based recommendations.
        recommendation_type: Type: 'similar', 'cheaper', 'healthier', 'complementary', or 'popular'.
        max_results: Maximum results. Default 5.
    """
    with _get_session() as session:
        ref_product = None
        if product_name:
            ref_product = fuzzy_match_product(product_name, session)

        all_products = session.exec(select(Product).where(Product.in_stock == True)).all()

        if recommendation_type == "cheaper" and ref_product:
            results = [
                p for p in all_products
                if p.category_id == ref_product.category_id and p.price < ref_product.price and p.id != ref_product.id
            ]
            results.sort(key=lambda p: p.price)
            label = f"cheaper alternatives to {ref_product.name}"

        elif recommendation_type == "healthier" and ref_product:
            results = [
                p for p in all_products
                if p.category_id == ref_product.category_id
                and (p.health_score or 0) > (ref_product.health_score or 0)
                and p.id != ref_product.id
            ]
            results.sort(key=lambda p: -(p.health_score or 0))
            label = f"healthier alternatives to {ref_product.name}"

        elif recommendation_type == "complementary" and ref_product:
            recipe_ids = session.exec(
                select(RecipeIngredient.recipe_id)
                .where(RecipeIngredient.product_id == ref_product.id)
            ).all()
            companion_ids = set()
            for rid in recipe_ids:
                companions = session.exec(
                    select(RecipeIngredient.product_id)
                    .where(RecipeIngredient.recipe_id == rid, RecipeIngredient.product_id != ref_product.id)
                ).all()
                companion_ids.update(pid for pid in companions if pid is not None)

            results = [p for p in all_products if p.id in companion_ids]
            label = f"products that go well with {ref_product.name}"

        elif recommendation_type == "popular":
            results = sorted(all_products, key=lambda p: -(p.popularity_score or 0))
            cat = None
            if ref_product:
                results = [p for p in results if p.category_id == ref_product.category_id and p.id != ref_product.id]
                cat_obj = session.get(Category, ref_product.category_id)
                cat = cat_obj.name if cat_obj else ""
            label = f"popular products" + (f" in {cat}" if cat else "")

        else:  # similar
            if ref_product:
                ref_tags = set(t.strip().lower() for t in ref_product.tags.split(",") if t.strip())
                candidates = [p for p in all_products if p.category_id == ref_product.category_id and p.id != ref_product.id]

                def tag_overlap(p):
                    p_tags = set(t.strip().lower() for t in p.tags.split(",") if t.strip())
                    return len(ref_tags & p_tags)

                candidates.sort(key=lambda p: -tag_overlap(p))
                results = candidates
                label = f"products similar to {ref_product.name}"
            else:
                results = sorted(all_products, key=lambda p: -(p.popularity_score or 0))
                label = "recommended products"

        results = results[:max_results]
        products_data = [_product_to_dict(p, session) for p in results]

        summary = f"Here are {len(products_data)} {label}."
        if not products_data:
            summary = f"No {label} found."

        result = {"summary": summary, "products": products_data}
        result = enrich_recommendations(result, context, recommendation_type, product_name)
        return json.dumps(result)


# --- Tool 13: check_allergens (Phase 4) ---

@tool
def check_allergens(
    product_names: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Check products against the user's allergen profile.

    Args:
        product_names: Comma-separated list of product names to check.
    """
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        pref = session.exec(
            select(UserPreference).where(UserPreference.session_id == session_id)
        ).first()

        user_allergens = set()
        if pref and pref.allergens:
            user_allergens = {a.strip().lower() for a in pref.allergens.split(",") if a.strip()}

        if not user_allergens:
            return json.dumps({
                "summary": "No allergen profile set for this session. All products are safe by default.",
                "safe": [],
                "warnings": [],
            })

        names = [n.strip() for n in product_names.split(",") if n.strip()]
        safe = []
        warnings = []

        for name in names:
            product = fuzzy_match_product(name, session)
            if not product:
                continue
            product_allergens = {a.strip().lower() for a in product.allergens.split(",") if a.strip()}
            conflicts = user_allergens & product_allergens
            if conflicts:
                warnings.append({
                    "product_name": product.name,
                    "allergens": list(conflicts),
                    "severity": "high",
                })
            else:
                safe.append({"product_name": product.name})

        if warnings:
            w_names = ", ".join(w["product_name"] for w in warnings)
            summary = f"WARNING: {w_names} contain allergens you should avoid."
        else:
            summary = "All checked products are safe for your allergen profile."

        return json.dumps({
            "summary": summary,
            "safe": safe,
            "warnings": warnings,
        })


# --- Tool 14: get_nutrition_analysis (Phase 4) ---

@tool
def get_nutrition_analysis(
    product_names: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Analyze nutrition for one or more products.

    Args:
        product_names: Comma-separated list of product names.
    """
    with _get_session() as session:
        names = [n.strip() for n in product_names.split(",") if n.strip()]
        products_data = []

        for name in names:
            product = fuzzy_match_product(name, session)
            if not product:
                continue

            verdict_parts = []
            if product.protein_g and product.protein_g > 10:
                verdict_parts.append("good source of protein")
            if product.fiber_g and product.fiber_g > 5:
                verdict_parts.append("high in fiber")
            if product.sugar_g and product.sugar_g > 15:
                verdict_parts.append("high in sugar")
            if product.sodium_mg and product.sodium_mg > 600:
                verdict_parts.append("high in sodium")
            if product.calories_per_serving and product.calories_per_serving < 100:
                verdict_parts.append("low calorie")
            if product.fat_g and product.fat_g < 3:
                verdict_parts.append("low fat")

            products_data.append({
                "name": product.name,
                "calories": product.calories_per_serving,
                "protein_g": product.protein_g,
                "fat_g": product.fat_g,
                "carbs_g": product.carbs_g,
                "fiber_g": product.fiber_g,
                "sugar_g": product.sugar_g,
                "sodium_mg": product.sodium_mg,
                "health_score": product.health_score,
                "verdict": ", ".join(verdict_parts) if verdict_parts else "balanced nutritional profile",
            })

        if not products_data:
            return json.dumps({"summary": "Could not find the specified products."})

        summaries = [f"{p['name']}: {p['health_score']:.0f}/100 health score — {p['verdict']}" for p in products_data]
        result = {"summary": "; ".join(summaries), "products": products_data}
        result = enrich_nutrition_analysis(result)
        return json.dumps(result)


# --- Tool 15: compare_products (Phase 4) ---

@tool
def compare_products(
    product_names: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Side-by-side comparison of 2-4 products.

    Args:
        product_names: Comma-separated list of 2-4 product names to compare.
    """
    with _get_session() as session:
        names = [n.strip() for n in product_names.split(",") if n.strip()]
        products = []
        for name in names[:4]:
            p = fuzzy_match_product(name, session)
            if p:
                products.append(p)

        if len(products) < 2:
            return json.dumps({"summary": "Need at least 2 products to compare. Could not find enough matches."})

        products_data = []
        for p in products:
            reviews = session.exec(select(Review).where(Review.product_id == p.id)).all()
            avg_rating = sum(r.rating for r in reviews) / len(reviews) if reviews else 0
            products_data.append({
                **_product_to_dict(p, session),
                "average_rating": round(avg_rating, 1),
                "review_count": len(reviews),
            })

        best_value = min(products_data, key=lambda p: p["price"])["name"]
        healthiest = max(products_data, key=lambda p: p.get("health_score") or 0)["name"]
        highest_rated = max(products_data, key=lambda p: p.get("average_rating") or 0)["name"]

        names_str = " vs ".join(p["name"] for p in products_data)
        verdict = f"Best value: {best_value}. Healthiest: {healthiest}. Highest rated: {highest_rated}."

        result = {
            "summary": f"Comparing {names_str}. {verdict}",
            "products": products_data,
            "best_value": best_value,
            "healthiest": healthiest,
            "highest_rated": highest_rated,
            "verdict": verdict,
        }
        result = enrich_product_comparison(result)
        return json.dumps(result)


# --- Tool 16: cook_with_ingredients (Phase 4) ---

@tool
def cook_with_ingredients(
    available_ingredients: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Find recipes you can make with ingredients you have on hand.

    Args:
        available_ingredients: Comma-separated list of ingredients you have.
    """
    with _get_session() as session:
        user_ingredients = [i.strip().lower() for i in available_ingredients.split(",") if i.strip()]

        recipes = session.exec(select(Recipe)).all()
        recipe_matches = []

        for recipe in recipes:
            ingredients = session.exec(
                select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe.id)
            ).all()

            total = len(ingredients)
            matched = 0
            missing = []
            for ing in ingredients:
                ing_name = ing.name.lower()
                if any(ui in ing_name or ing_name in ui for ui in user_ingredients):
                    matched += 1
                else:
                    product = session.get(Product, ing.product_id) if ing.product_id else None
                    missing.append({
                        "name": ing.name,
                        "estimated_cost": product.price if product else None,
                    })

            match_pct = (matched / total * 100) if total > 0 else 0
            if match_pct > 0:
                missing_cost = sum(m["estimated_cost"] or 0 for m in missing)
                recipe_matches.append({
                    "name": recipe.name,
                    "cuisine": recipe.cuisine,
                    "difficulty": recipe.difficulty,
                    "total_time_min": recipe.prep_time_min + recipe.cook_time_min,
                    "match_pct": round(match_pct, 0),
                    "missing_ingredients": missing,
                    "total_missing_cost": round(missing_cost, 2),
                })

        recipe_matches.sort(key=lambda r: -r["match_pct"])
        top = recipe_matches[:5]

        if not top:
            summary = "Could not find any recipes matching those ingredients."
        else:
            summary = f"Found {len(top)} recipes you can make. Best match: {top[0]['name']} ({top[0]['match_pct']:.0f}% ingredient match)."

        result = {"summary": summary, "recipes": top}
        result = enrich_cook_with_ingredients(result, user_ingredients)
        return json.dumps(result)


# --- Tool 17: get_personalized_recommendations (Phase 4) ---

@tool
def get_personalized_recommendations(
    context: str = "",
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Get personalized product recommendations based on purchase history and preferences.

    Args:
        context: Optional context like 'breakfast', 'dinner', 'snacks' to focus recommendations.
    """
    session_id = state.get("session_id", "") if state else ""
    with _get_session() as session:
        pref = session.exec(
            select(UserPreference).where(UserPreference.session_id == session_id)
        ).first()

        history = session.exec(
            select(PurchaseHistory).where(PurchaseHistory.session_id == session_id)
        ).all()

        if not history:
            all_products = session.exec(select(Product).where(Product.in_stock == True)).all()
            popular = sorted(all_products, key=lambda p: -(p.popularity_score or 0))[:5]
            return json.dumps({
                "summary": "No purchase history found. Here are our most popular products.",
                "products": [_product_to_dict(p, session) for p in popular],
                "reasoning": "Based on overall popularity since no purchase history is available.",
            })

        purchased_ids = {ph.product_id for ph in history}
        purchased_cat_ids = set()
        for ph in history:
            product = session.get(Product, ph.product_id)
            if product:
                purchased_cat_ids.add(product.category_id)

        all_products = session.exec(select(Product).where(Product.in_stock == True)).all()
        candidates = [p for p in all_products if p.id not in purchased_ids and p.category_id in purchased_cat_ids]

        if pref and pref.dietary_restrictions:
            restrictions = {r.strip().lower() for r in pref.dietary_restrictions.split(",") if r.strip()}
            candidates = [p for p in candidates if not restrictions.intersection(
                set(t.strip().lower() for t in p.tags.split(",") if t.strip())
            )]

        if context:
            ctx = context.lower()
            candidates = [
                p for p in candidates
                if ctx in p.tags.lower() or ctx in p.description.lower() or ctx in p.name.lower()
            ]

        candidates.sort(key=lambda p: -(p.popularity_score or 0))
        top = candidates[:5]

        reasoning_parts = []
        if purchased_cat_ids:
            cat_names = []
            for cid in purchased_cat_ids:
                cat = session.get(Category, cid)
                if cat:
                    cat_names.append(cat.name)
            reasoning_parts.append(f"You frequently shop in: {', '.join(cat_names)}")
        if pref and pref.favorite_cuisines:
            reasoning_parts.append(f"Favorite cuisines: {pref.favorite_cuisines}")

        products_data = [_product_to_dict(p, session) for p in top]
        base_reasoning = ". ".join(reasoning_parts) if reasoning_parts else "Based on your shopping patterns."

        # Build context for LLM enrichment
        pref_dict = None
        if pref:
            pref_dict = {
                "dietary_restrictions": pref.dietary_restrictions,
                "allergens": pref.allergens,
                "favorite_cuisines": pref.favorite_cuisines,
                "household_size": pref.household_size,
                "budget_preference": pref.budget_preference,
            }
        history_products = []
        for ph in history:
            hp = session.get(Product, ph.product_id)
            if hp:
                history_products.append(hp.name)
        history_summary = f"Frequently bought: {', '.join(history_products[:10])}" if history_products else "No history"

        result = {
            "summary": f"Here are {len(top)} personalized recommendations for you.",
            "products": products_data,
            "reasoning": base_reasoning,
        }
        result = enrich_personalized_recommendations(result, context, pref_dict, history_summary)
        return json.dumps(result)


# --- Tool 18: lookup_policy (RAG) ---

@tool
def lookup_policy(
    question: str,
    state: Annotated[dict, InjectedState] = None,
) -> str:
    """Look up store policies (returns, delivery, loyalty, payment, price matching, privacy, store hours, etc.).

    Args:
        question: The customer's policy question.
    """
    result = answer_policy_question(question)
    return json.dumps({
        "summary": result["answer"],
        "answer": result["answer"],
        "source_policies": result["source_policies"],
        "confidence": result["confidence"],
    })


# --- All tools registry ---

ALL_TOOLS = [
    search_products,
    get_product_details,
    add_to_cart,
    remove_from_cart,
    view_cart,
    generate_shopping_list,
    view_shopping_list,
    search_recipes,
    get_recipe_details,
    recipe_to_shopping_list,
    get_review_summary,
    get_recommendations,
    check_allergens,
    get_nutrition_analysis,
    compare_products,
    cook_with_ingredients,
    get_personalized_recommendations,
    lookup_policy,
]
