# Refactor Roadmap: Conversational Grocery Assistant (Reconciled)

Goal: evolve current PoC into a production-shaped, locally-deployable single-agent app.
Reconciles my roadmap + deep-research-report.md into ONE plan.
Labels: [F]=sourced fact, [J]=judgment, [A]=assumption, [Q]=open question.

## Progress Tracker

Status legend: `[ ]` not started · `[~]` in progress · `[x]` done · `[!]` blocked.
The phase checkboxes below are the single source of truth. Update the rollup + log as you go.

Phase rollup:

| Phase | Title | Status | Notes |
| --- | --- | --- | --- |
| 0 | Data & runtime foundations | not started | |
| 1 | Typed contracts & streaming protocol | not started | |
| 2 | Core domain spine | not started | |
| 3 | Stateful tools (cart & lists) | not started | |
| 4 | Safety enforcement | not started | |
| 5 | Human-in-the-loop approval | not started | |
| 6 | Retrieval quality | not started | parallelizable after P1 |
| 7 | Frontend contract & UX | not started | |
| 8 | Production-shaping & scale | not started | |

Activity log (newest first):

- 2026-06-16 — Reordered into dependency-driven build sequence (9 phases); test harness in P0, feature tests ship with features.
- 2026-06-16 — Plan reconciled, saved to repo, progress tracking added.

## Locked decisions (user-directed)
- DB/vector: **PostgreSQL + pgvector** now. pgvector is a Postgres extension => Postgres is the PoC datastore. Exact search first, add HNSW, benchmark recall vs exact.
- Memory: **LangGraph/LangChain Store** for cross-thread long-term memory (preferences/dietary profile). Postgres checkpointer owns thread/conversation state + HITL.
- Allergen: **deterministic guardrail middleware** intercepts cart/list writes, blocks/flags conflicts regardless of model output.

## Reconciled forks
1. Vector → pgvector/Postgres now (drops sqlite-vec AND keep-NumPy/SQLite-WAL). Lexical via Postgres FTS (tsvector/GIN). NumPy removed as a runtime vector-search dependency; pgvector `<=>`/`<->` operators + ORDER BY/LIMIT (HNSW) replace the brute-force NumPy similarity layer.
2. Preferences → LangGraph Store (user). [J] Mirror critical fields (allergens, dietary) to relational tables so guardrail/services query transactionally; Store = canonical agent profile, relational = enforcement copy; kept in sync by update_preferences.
3. Identity → opaque session id in HttpOnly+Secure+SameSite cookie (report's choice; safer than localStorage). Anonymous-first; later account-merge.
4. Allergen → middleware (user). KEEP a queryable allergen tool too (evidence-path) for explicit Q&A; middleware enforces write path.
5. Tools → consolidate (report): mutate_cart (add|set_quantity|decrement|remove|clear) + mutate_shopping_list; ~16 core tools.

## Fold-ins from report
- SSE: per-event id + Last-Event-ID resume, keep-alive pings, named taxonomy (message.delta/completed, status, artifact.*, interrupt.approval, warning.allergen/nutrition, error, done); sse-starlette.
- Allergen 3-state safe/unsafe/unknown; "may contain"=high-risk; never assert safe without declared evidence.
- field_completeness (declared|derived|missing|stale) on product reads.
- List = versioned object + provenance (agent_parse|recipe_import|user_edit) + statuses draft|approved|edited|archived; two-phase extract-normalise→approve-commit; low-confidence unresolved.
- Nutrition: per-100g/ml AND per-serving; labelled heuristics + medical-advice boundary.
- idempotency_key on cart mutations.
- Recipe→list: normalise units, merge on ingredient_key, flag mismatches.
- Comparison winners only on transparent criteria; no vague "best overall".
- Guardrails: PII + prompt-injection + exfiltration + answer templates; optional model-based check on high-risk food outputs.
- Streaming preambles before tool-heavy work.
- Strict/provider-native structured output; conservative entity capture, confirm fuzzy refs before mutate.

## Kept from my plan
- Fix config model name; async enrichment calls; move seed+embeddings off request-path init_db.
- ModelRetry + ToolRetry middleware. session/user id via context_schema.
- Per-session token budget + rate limiting. Frontend: no forced auto-tab-switch; optimistic cart w/ rollback.
- Wire dropped policy_answer + missing enrichment fields. Pydantic→OpenAPI→openapi-typescript typed contracts.

## Thesis (both agree)
ONE primary create_agent v1 = orchestrator (chooses op + explains). ALL business logic in deterministic typed Python services behind tools; LLM never the arithmetic/authority layer. Multi-agent only later as specialist subagents-as-tools.

---

## Build order

Phases are ordered by dependency, not theme: stand up the datastore + runtime, lock the typed wire format, build the domain spine, then the write tools, then layer safety/HITL on top, with retrieval as a parallel track once contracts exist. Each phase ends in something runnable. Test/eval harness lands in Phase 0; every feature task ships with its own tests/evals (noted inline).

Critical path: 0 → 1 → 2 → 3 → 4 → 5. Phase 6 (retrieval) depends only on 0–1 and can run in parallel. Phases 7–8 follow the features they render/observe.

## PHASE 0 — Data & runtime foundations
Bedrock: nothing else can be built or tested until the datastore, persistence, and runtime hygiene exist.
- [ ] 0.1 Postgres + pgvector via docker-compose; migrate SQLModel schema to Postgres.
- [ ] 0.2 Move seed + embedding generation off request-path init_db into a CLI/migration (repeatable seeding for dev + test DBs).
- [ ] 0.3 Durable persistence: AsyncPostgresSaver checkpointer + Postgres-backed LangGraph Store.
- [ ] 0.4 Runtime hygiene: fix config model name; async LLM client; session/user id via context_schema; ModelRetry + ToolRetry middleware.
- [ ] 0.5 Identity: opaque session id in HttpOnly/Secure/SameSite cookie; key carts/lists/threads to it; design later account-merge.
- [ ] 0.6 Test/eval harness infrastructure ONLY: seeded-PG pytest fixture, golden-transcript eval runner skeleton + 1 smoke case, contract-test mechanism. (Feature tests ship with their feature.)

## PHASE 1 — Typed contracts & streaming protocol
Depends: 0. Lock the wire format before building tools/SSE/frontend so everything downstream is typed once and never drifts.
- [ ] 1.1 Tool outputs + SSE events = Pydantic discriminated unions (type literal); stop json guess/swallow in chat.py.
- [ ] 1.2 SSE transport: sse-starlette/EventSourceResponse; per-event id + Last-Event-ID resume + keep-alive pings; named taxonomy (message.delta/completed, status, artifact.*, interrupt.approval, warning.*, error, done).
- [ ] 1.3 Generate frontend api.ts from FastAPI OpenAPI (openapi-typescript); replace hand-written duplicates.
- [ ] 1.4 Streaming preambles: short status sentence before tool-heavy work.
- Tests: contract test (events ⊆ generated TS types) goes green here.

## PHASE 2 — Core domain spine
Depends: 0,1. ID resolution + preferences are prerequisites for nearly every tool and the allergen guardrail; build them before the tools that rely on them.
- [ ] 2.1 ID-based product resolution; name→candidates disambiguation returns ids for the model to pick; remove fuzzy_match silent mismatch.
- [ ] 2.2 field_completeness (declared|derived|missing|stale) on product reads.
- [ ] 2.3 Preferences foundation: controlled-vocab allergens/dietary as normalized relational tables + LangGraph Store canonical profile; update_preferences tool keeps them in sync (confirm high-impact, audit ts).
- Tests: resolution unit tests; preference round-trip + Store/relational sync.

## PHASE 3 — Stateful tools (cart & lists)
Depends: 2. These typed transactional tools are the write surface that safety middleware and HITL hook into.
- [ ] 3.1 Consolidate to mutate_cart (add|set_quantity|decrement|remove|clear) + mutate_shopping_list; idempotent (idempotency_key), single transaction, typed CartSummary/ShoppingList payloads, server-side totals.
- [ ] 3.2 Shopping list = versioned object + provenance (agent_parse|recipe_import|user_edit) + statuses (draft|approved|edited|archived); two-phase extract-normalise→approve-commit; low-confidence items unresolved.
- [ ] 3.3 Recipe→list import: normalise units, merge on ingredient_key, flag mismatches.
- Tests: cart math, idempotency, list merge keys.

## PHASE 4 — Safety enforcement
Depends: 2 (prefs, resolution), 3 (write path to guard). Enforce deterministically once there's a profile and a write surface.
- [ ] 4.1 Allergen guardrail middleware intercepting mutate_cart/list: block/flag conflicts vs stored allergens, enforced regardless of model; 3-state safe/unsafe/unknown; "may contain"=high-risk. Plus queryable allergen tool returning decision + evidence path.
- [ ] 4.2 Nutrition deterministic verdicts: per-100g/ml + per-serving; labelled heuristics; medical-advice boundary; pure health_score fn.
- [ ] 4.3 Privacy & guardrails: scope all queries by session/user id; PII + prompt-injection + exfiltration guardrails + answer templates; never log raw identifiers.
- Tests: allergen block + 3-state + may-contain eval; nutrition verdicts; cross-session isolation.

## PHASE 5 — Human-in-the-loop approval
Depends: 0 (durable checkpointer), 1 (interrupt.approval event), 3 (list finalize).
- [ ] 5.1 Approval HITL via interrupt()/HumanInTheLoopMiddleware on list finalize; ListApprovalPayload; ApprovalCard resumes SAME thread via Command(resume=...); survives restart (Postgres checkpointer).
- Tests: finalize interrupt → resume approve/edit/regenerate same thread; survives simulated restart.

## PHASE 6 — Retrieval quality
Depends: 0 (pgvector), 1 (typed results). Independent of Phases 3–5 — can run as a parallel track once 0–1 land.
- [ ] 6.1 pgvector for product+policy embeddings; exact search first → add HNSW; drop JSON-string embeddings + NumPy similarity.
- [ ] 6.2 Hybrid: Postgres FTS (tsvector/GIN) + pgvector KNN via RRF; deterministic ranker (lexical+vector+popularity+stock+rules) returns score_breakdown+match_reasons; optional cached LLM rerank.
- [ ] 6.3 Policy RAG: section-aware chunking; inline citations (doc+section+chunk id); refuse on weak retrieval; wire policy_answer end-to-end + Policies tab.
- [ ] 6.4 Recommendations strategy engine (deterministic candidates → LLM rationale only); tracked popularity signals (views/add-to-cart/purchases); cook_with coverage-ranking, curated/labelled substitutions only, never substitute allergens.
- Tests: hybrid recall@k vs current; HNSW vs exact; policy grounding/citations.

## PHASE 7 — Frontend contract & UX
Depends: 1 (types/events) + the feature phases whose artefacts it renders.
- [ ] 7.1 Consume generated TS types; discriminated-union event switch; Last-Event-ID reconnect handling.
- [ ] 7.2 Wire review enrichment, recommendation_reason, allergen severity styling, policy_answer + Policies tab.
- [ ] 7.3 No forced auto-tab-switch; optimistic cart updates with rollback.

## PHASE 8 — Production-shaping & scale
Depends: features in place.
- [ ] 8.1 LangSmith tracing + structured logs/metrics; stop silent error swallow.
- [ ] 8.2 Per-session token budget + rate limiting.
- [ ] 8.3 Scale: HNSW tuning + partial indexes for filtered vector search; specialist subagents-as-tools only on evidence.

---

## Relevant files
- backend/app/agent/graph.py — PG checkpointer+Store, middleware (allergen guardrail, retries, HITL), context_schema.
- backend/app/agent/tools.py — consolidate mutate_*; ID resolution; idempotency; typed outputs; update_preferences; allergen tool; HITL finalize.
- backend/app/agent/system_prompt.py — slim; preamble + medical/uncertainty rules.
- backend/app/api/chat.py — typed SSE union + ids + Last-Event-ID; wire policy_answer; sse-starlette.
- backend/app/services/embeddings.py + search.py — pgvector + PG FTS hybrid + RRF + score_breakdown.
- backend/app/services/policy_rag.py — section-aware chunking + citations + refusal.
- backend/app/services/nutrition.py — pure health_score, per-100g/serving, labelled thresholds.
- backend/app/services/llm_enrich.py + llm_schemas.py — async, deterministic-first, strict structured output.
- backend/app/data/models.py + database.py — PG engine, pgvector cols, normalized allergens/tags, versioned list+provenance, field_completeness, seeding out of startup.
- backend/config.py — fix model name; db url, token budget, cookie flags, paths.
- frontend/src/types/* — generated api.ts.
- frontend/src/hooks/useChat.ts + store/appStore.ts — discriminated events, Last-Event-ID, policy handler, optimistic cart, no auto-tab-switch.
- frontend/src/components/chat/ApprovalCard.tsx — resume-thread HITL.
- deploy: docker-compose (Postgres+pgvector), migrations.

## Verification
- pytest tool tests on seeded PG (resolution, cart math, allergen block+3-state, nutrition verdicts, list merge).
- Agent evals: tool choice + allergen refusal/unknown + policy grounding/citations + no hallucinated price/qty.
- Contract test: events validate vs generated TS types.
- HITL test: finalize interrupt, resume approve/edit/regenerate same thread; survives restart.
- Retrieval eval: hybrid recall@k vs current; pgvector HNSW vs exact.
- Privacy: cross-session isolation; cookie flags; no raw ids in logs.
- Manual: refresh keeps convo+prefs; restart keeps cart/list/thread; SSE reconnect via Last-Event-ID.

## Open questions
1. [Q] Approval scope: list-finalize only vs also large cart/over-budget. Rec: start list-finalize.
2. [Q] Enrichment depth: opt-in per tool; deterministic data always present.
3. [Q] Reviews influence ranking vs explanation only. Rec: explanation-only first.
4. [Q] Retention/minimisation: define TTL + deletion for anonymous sessions.
