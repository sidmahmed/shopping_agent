"""Embedding-based semantic search with LLM reranking for products."""

import json
import logging
from functools import lru_cache

import numpy as np
from langchain_openai import OpenAIEmbeddings
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from backend.config import settings
from backend.app.data.models import Product, ProductEmbedding, Category

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embeddings_model() -> OpenAIEmbeddings:
    kwargs = {
        "model": settings.EMBEDDING_MODEL,
        "dimensions": settings.EMBEDDING_DIM,
    }

    if settings.OPENAI_API_KEY:
        kwargs["api_key"] = settings.OPENAI_API_KEY
    if settings.OPENAI_BASE_URL:
        kwargs["base_url"] = settings.OPENAI_BASE_URL

    return OpenAIEmbeddings(**kwargs)


def _embedding_dim(embedding_json: str) -> int | None:
    try:
        vector = json.loads(embedding_json)
    except json.JSONDecodeError:
        return None
    return len(vector) if isinstance(vector, list) else None


def product_to_text(p: Product, category_name: str = "") -> str:
    """Build the text representation used for embedding a product."""
    parts = [p.name, p.brand, p.description]
    if category_name:
        parts.append(category_name)
    if p.tags:
        parts.append(p.tags.replace(",", " "))
    if p.allergens:
        parts.append(f"allergens: {p.allergens}")
    return " | ".join(part for part in parts if part)


def generate_product_embeddings(session: Session) -> None:
    """Generate and store embeddings for all products that don't have one yet."""
    products = session.exec(select(Product)).all()
    existing_rows = session.exec(select(ProductEmbedding)).all()
    existing_by_product_id = {row.product_id: row for row in existing_rows}

    for row in existing_rows:
        if _embedding_dim(row.embedding_json) != settings.EMBEDDING_DIM:
            session.delete(row)
            existing_by_product_id.pop(row.product_id, None)

    to_embed = [p for p in products if p.id not in existing_by_product_id]
    if not to_embed:
        logger.info("All product embeddings already exist, skipping.")
        return

    model = get_embeddings_model()
    categories = {c.id: c.name for c in session.exec(select(Category)).all()}

    texts = [product_to_text(p, categories.get(p.category_id, "")) for p in to_embed]

    batch_size = 20
    all_vectors = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vectors = model.embed_documents(batch)
        all_vectors.extend(vectors)

    for product, text, vector in zip(to_embed, texts, all_vectors):
        pe = ProductEmbedding(
            product_id=product.id,
            text=text,
            embedding_json=json.dumps(vector),
        )
        session.add(pe)

    session.commit()
    logger.info("Generated embeddings for %d products.", len(to_embed))


class ProductIndex:
    """In-memory vector index for fast cosine similarity search."""

    def __init__(self):
        self._product_ids: list[int] = []
        self._matrix: np.ndarray | None = None
        self._loaded = False

    def load(self, session: Session) -> None:
        rows = session.exec(
            select(ProductEmbedding).order_by(ProductEmbedding.product_id)
        ).all()
        if not rows:
            logger.warning("No product embeddings found in DB.")
            self._loaded = True
            return

        self._product_ids = [r.product_id for r in rows]
        vectors = [json.loads(r.embedding_json) for r in rows]
        self._matrix = np.array(vectors, dtype=np.float32)
        norms = np.linalg.norm(self._matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._matrix = self._matrix / norms
        self._loaded = True
        logger.info("Loaded product index with %d embeddings.", len(rows))

    @property
    def is_ready(self) -> bool:
        return self._loaded and self._matrix is not None

    def search(self, query_embedding: list[float], top_k: int = 20) -> list[tuple[int, float]]:
        """Return (product_id, similarity_score) pairs sorted descending."""
        if not self.is_ready:
            return []

        q = np.array(query_embedding, dtype=np.float32)
        q_norm = np.linalg.norm(q)
        if q_norm == 0:
            return []
        q = q / q_norm

        scores = self._matrix @ q
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [(self._product_ids[i], float(scores[i])) for i in top_indices]


_index = ProductIndex()


def get_product_index() -> ProductIndex:
    return _index


def embed_query(text: str) -> list[float]:
    model = get_embeddings_model()
    return model.embed_query(text)


class RerankResult(BaseModel):
    """Structured output for LLM reranking."""
    ranked_indices: list[int] = Field(
        description="Product numbers from the candidate list, ordered by relevance to the search query (most relevant first). Use the 1-based numbering from the candidate list."
    )


def rerank_with_llm(
    query: str,
    candidates: list[dict],
    top_n: int = 10,
) -> list[dict]:
    """Use the LLM to rerank search candidates for relevance to query.

    Each candidate dict must have at least: id, name, brand, description, price, tags.
    Returns the reranked list (top_n items).
    """
    if len(candidates) <= 1:
        return candidates[:top_n]

    from backend.app.llm.client import get_llm

    numbered = []
    for i, c in enumerate(candidates):
        tags = c.get("tags", "")
        if isinstance(tags, list):
            tags = ", ".join(tags)
        numbered.append(
            f"{i + 1}. {c['name']} ({c['brand']}) - ${c['price']} | {c.get('description', '')} | tags: {tags}"
        )

    prompt = (
        f"A shopper searched for: \"{query}\"\n\n"
        f"Here are candidate products:\n"
        + "\n".join(numbered)
        + f"\n\nRank the top {min(top_n, len(candidates))} most relevant products for this search query. "
        "Consider semantic relevance, not just keyword overlap."
    )

    llm = get_llm()
    structured_llm = llm.with_structured_output(RerankResult).with_config(
        {"tags": ["internal_llm"]}
    )
    try:
        result: RerankResult = structured_llm.invoke(prompt)
        # Convert 1-indexed to 0-indexed and filter valid indices
        reranked = []
        seen = set()
        for idx in result.ranked_indices:
            i = idx - 1
            if 0 <= i < len(candidates) and i not in seen:
                reranked.append(candidates[i])
                seen.add(i)
        # Append any candidates the LLM missed
        for i, c in enumerate(candidates):
            if i not in seen and len(reranked) < top_n:
                reranked.append(c)
        return reranked[:top_n]
    except Exception as e:
        logger.warning("LLM reranking failed (%s), returning embedding order.", e)
        return candidates[:top_n]
