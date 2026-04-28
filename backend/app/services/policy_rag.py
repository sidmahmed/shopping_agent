"""RAG pipeline for store policy Q&A — chunk, embed, index, search, answer."""

import json
import logging
from pathlib import Path

import numpy as np
from sqlmodel import Session, select

from backend.config import settings
from backend.app.data.models import PolicyChunk
from backend.app.services.embeddings import get_embeddings_model, embed_query
from backend.app.services.llm_schemas import PolicyAnswer

logger = logging.getLogger(__name__)

POLICIES_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"

# Map filename stem → human-readable policy area
_POLICY_AREAS = {
    "returns_refunds": "Returns & Refunds",
    "delivery_shipping": "Delivery & Shipping",
    "loyalty_rewards": "Loyalty & Rewards",
    "payment_methods": "Payment Methods",
    "price_matching": "Price Matching",
    "privacy_data": "Privacy & Data",
    "general_store": "General Store Policies",
}

CHUNK_WORD_TARGET = 200
CHUNK_OVERLAP_WORDS = 40


# ── Chunking ──────────────────────────────────────────────────────────


def _chunk_text(text: str, target: int = CHUNK_WORD_TARGET, overlap: int = CHUNK_OVERLAP_WORDS) -> list[str]:
    """Split text into ~target-word chunks with overlap."""
    words = text.split()
    if len(words) <= target:
        return [text]

    chunks = []
    start = 0
    while start < len(words):
        end = start + target
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start = end - overlap
    return chunks


def chunk_policy_docs() -> list[dict]:
    """Read all .md files from policies/ dir, split into chunks with metadata."""
    all_chunks = []
    for md_file in sorted(POLICIES_DIR.glob("*.md")):
        stem = md_file.stem
        policy_area = _POLICY_AREAS.get(stem, stem.replace("_", " ").title())
        text = md_file.read_text(encoding="utf-8")
        chunks = _chunk_text(text)
        for i, chunk in enumerate(chunks):
            all_chunks.append({
                "source_file": md_file.name,
                "policy_area": policy_area,
                "chunk_index": i,
                "text": chunk,
            })
    logger.info("Chunked %d policy documents into %d chunks.", len(list(POLICIES_DIR.glob("*.md"))), len(all_chunks))
    return all_chunks


# ── Embedding + DB storage ────────────────────────────────────────────


def generate_policy_embeddings(session: Session) -> None:
    """Embed all policy chunks and store in PolicyChunk table (skip existing)."""
    existing_chunks = session.exec(select(PolicyChunk)).all()
    if existing_chunks:
        try:
            first_vector = json.loads(existing_chunks[0].embedding_json)
        except json.JSONDecodeError:
            first_vector = None

        if isinstance(first_vector, list) and len(first_vector) == settings.EMBEDDING_DIM:
            logger.info("Policy chunks already exist (%d), skipping.", len(existing_chunks))
            return

        logger.info("Policy embedding dimensions changed; regenerating policy chunks.")
        for chunk in existing_chunks:
            session.delete(chunk)
        session.commit()

    chunks = chunk_policy_docs()
    if not chunks:
        logger.warning("No policy documents found in %s", POLICIES_DIR)
        return

    model = get_embeddings_model()
    texts = [c["text"] for c in chunks]

    batch_size = 20
    all_vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vectors = model.embed_documents(batch)
        all_vectors.extend(vectors)

    for chunk_meta, vector in zip(chunks, all_vectors):
        pc = PolicyChunk(
            source_file=chunk_meta["source_file"],
            policy_area=chunk_meta["policy_area"],
            chunk_index=chunk_meta["chunk_index"],
            text=chunk_meta["text"],
            embedding_json=json.dumps(vector),
        )
        session.add(pc)

    session.commit()
    logger.info("Generated embeddings for %d policy chunks.", len(chunks))


# ── In-memory index ──────────────────────────────────────────────────


class PolicyIndex:
    """In-memory vector index for policy chunks (same pattern as ProductIndex)."""

    def __init__(self):
        self._chunk_ids: list[int] = []
        self._matrix: np.ndarray | None = None
        self._texts: dict[int, str] = {}
        self._areas: dict[int, str] = {}
        self._loaded = False

    def load(self, session: Session) -> None:
        rows = session.exec(select(PolicyChunk).order_by(PolicyChunk.id)).all()
        if not rows:
            logger.warning("No policy chunks found in DB.")
            self._loaded = True
            return

        self._chunk_ids = [r.id for r in rows]
        self._texts = {r.id: r.text for r in rows}
        self._areas = {r.id: r.policy_area for r in rows}
        vectors = [json.loads(r.embedding_json) for r in rows]
        self._matrix = np.array(vectors, dtype=np.float32)
        norms = np.linalg.norm(self._matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._matrix = self._matrix / norms
        self._loaded = True
        logger.info("Loaded policy index with %d chunks.", len(rows))

    @property
    def is_ready(self) -> bool:
        return self._loaded and self._matrix is not None

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[tuple[int, float]]:
        """Return (chunk_id, similarity_score) pairs sorted descending."""
        if not self.is_ready:
            return []
        q = np.array(query_embedding, dtype=np.float32)
        q_norm = np.linalg.norm(q)
        if q_norm == 0:
            return []
        q = q / q_norm
        scores = self._matrix @ q
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [(self._chunk_ids[i], float(scores[i])) for i in top_indices]

    def get_text(self, chunk_id: int) -> str:
        return self._texts.get(chunk_id, "")

    def get_area(self, chunk_id: int) -> str:
        return self._areas.get(chunk_id, "")


_policy_index = PolicyIndex()


def get_policy_index() -> PolicyIndex:
    return _policy_index


# ── Search + LLM answer ──────────────────────────────────────────────


def search_policies(query: str, top_k: int = 5) -> list[dict]:
    """Embed query → cosine search → return top-k chunk dicts."""
    idx = get_policy_index()
    if not idx.is_ready:
        return []
    q_vec = embed_query(query)
    results = idx.search(q_vec, top_k=top_k)
    return [
        {"chunk_id": cid, "score": score, "text": idx.get_text(cid), "policy_area": idx.get_area(cid)}
        for cid, score in results
    ]


def answer_policy_question(question: str) -> dict:
    """Search policy chunks → pass to LLM with structured output → return PolicyAnswer dict."""
    chunks = search_policies(question, top_k=5)
    if not chunks:
        return {
            "answer": "I'm sorry, I don't have policy information available at the moment. Please contact customer service for help.",
            "source_policies": [],
            "confidence": "low",
        }

    context_parts = []
    for c in chunks:
        context_parts.append(f"[{c['policy_area']}]\n{c['text']}")
    context = "\n\n---\n\n".join(context_parts)

    prompt = (
        "You are a helpful store assistant. Answer the customer's question using ONLY the policy information provided below. "
        "If the policies don't contain enough information, say so honestly.\n\n"
        f"POLICY CONTEXT:\n{context}\n\n"
        f"CUSTOMER QUESTION: {question}"
    )

    from backend.app.llm.client import get_llm

    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(PolicyAnswer).with_config(
            {"tags": ["internal_llm"]}
        )
        result: PolicyAnswer = structured_llm.invoke(prompt)
        return result.model_dump()
    except Exception as e:
        logger.warning("LLM policy answer failed (%s), returning raw chunks.", e)
        combined_text = " ".join(c["text"][:200] for c in chunks[:3])
        areas = list(dict.fromkeys(c["policy_area"] for c in chunks))
        return {
            "answer": combined_text,
            "source_policies": areas,
            "confidence": "low",
        }
