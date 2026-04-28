"""Product and recipe search using embedding similarity + LLM reranking."""

import logging

from sqlmodel import Session, select

from backend.config import settings
from backend.app.data.models import Product, Recipe, Category
from backend.app.services.embeddings import (
    embed_query,
    get_product_index,
    rerank_with_llm,
)

logger = logging.getLogger(__name__)


def _product_to_search_dict(p: Product, session: Session) -> dict:
    cat = session.get(Category, p.category_id)
    return {
        "id": p.id,
        "name": p.name,
        "brand": p.brand,
        "description": p.description,
        "price": p.price,
        "tags": p.tags,
        "category": cat.name if cat else "",
        "category_id": p.category_id,
        "in_stock": p.in_stock,
        "health_score": p.health_score,
        "popularity_score": p.popularity_score,
    }


def fuzzy_match_product(name: str, session: Session) -> Product | None:
    """Find a single product by name using embedding similarity.

    Falls back to substring matching if the embedding index isn't ready.
    """
    query = name.strip()
    if not query:
        return None

    # Try embedding search first
    index = get_product_index()
    if index.is_ready:
        q_vec = embed_query(query)
        hits = index.search(q_vec, top_k=5)
        if hits:
            # Return the top hit
            product = session.get(Product, hits[0][0])
            if product:
                return product

    # Fallback: substring matching
    q_lower = query.lower()
    products = session.exec(select(Product)).all()
    matches = []
    for p in products:
        if q_lower in p.name.lower() or q_lower in p.brand.lower():
            matches.append(p)
    if not matches:
        for p in products:
            if any(word in p.name.lower() for word in q_lower.split()):
                matches.append(p)
    if not matches:
        return None
    matches.sort(key=lambda p: len(p.name))
    return matches[0]


def search_products_query(
    query: str,
    category: str | None,
    tags: str | None,
    min_price: float | None,
    max_price: float | None,
    sort_by: str,
    limit: int,
    session: Session,
) -> list[Product]:
    """Search products using embedding retrieval + LLM reranking.

    Pipeline:
    1. Embed the query and retrieve top-K candidates by cosine similarity.
    2. Apply hard filters (category, tags, price).
    3. Send filtered candidates to LLM for reranking.
    4. Apply sort overrides if requested.
    """
    index = get_product_index()

    # ----- Stage 1: Candidate retrieval -----
    if query and index.is_ready:
        q_vec = embed_query(query)
        hits = index.search(q_vec, top_k=settings.SEARCH_TOP_K)
        hit_ids = [pid for pid, _ in hits]
        # Preserve similarity order
        id_to_score = {pid: score for pid, score in hits}
        products = []
        for pid in hit_ids:
            p = session.get(Product, pid)
            if p:
                products.append(p)
    else:
        # No query or index not ready — return all products
        products = list(session.exec(select(Product)).all())
        id_to_score = {}

    # ----- Stage 2: Hard filters -----
    results = products

    if category:
        cat_q = category.lower()
        cats = session.exec(select(Category)).all()
        matching_cat_ids = [c.id for c in cats if cat_q in c.name.lower()]
        if matching_cat_ids:
            results = [p for p in results if p.category_id in matching_cat_ids]

    if tags:
        tag_list = [t.strip().lower() for t in tags.split(",")]
        results = [
            p for p in results
            if any(tag in p.tags.lower() for tag in tag_list)
        ]

    if min_price is not None:
        results = [p for p in results if p.price >= min_price]
    if max_price is not None:
        results = [p for p in results if p.price <= max_price]

    # ----- Stage 3: LLM reranking (only when query-driven) -----
    if query and len(results) > 1:
        candidates_for_rerank = [_product_to_search_dict(p, session) for p in results]
        reranked = rerank_with_llm(query, candidates_for_rerank, top_n=settings.RERANK_TOP_N)
        reranked_ids = [c["id"] for c in reranked]
        id_to_product = {p.id: p for p in results}
        results = [id_to_product[pid] for pid in reranked_ids if pid in id_to_product]

    # ----- Stage 4: Sort overrides -----
    if sort_by == "price_low":
        results.sort(key=lambda p: p.price)
    elif sort_by == "price_high":
        results.sort(key=lambda p: -p.price)
    elif sort_by == "rating":
        results.sort(key=lambda p: -(p.popularity_score or 0))
    # else: keep reranked / similarity order

    return results[:limit]


def fuzzy_match_recipe(name: str, session: Session) -> Recipe | None:
    """Match a recipe by name using substring matching."""
    query = name.strip().lower()
    recipes = session.exec(select(Recipe)).all()
    matches = []
    for r in recipes:
        if query in r.name.lower() or query in r.description.lower():
            matches.append(r)
    if not matches:
        for r in recipes:
            if any(word in r.name.lower() for word in query.split()):
                matches.append(r)
    if not matches:
        return None
    matches.sort(key=lambda r: len(r.name))
    return matches[0]
