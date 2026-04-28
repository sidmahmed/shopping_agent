# Grocery Shopping Assistant

A personalized LLM-powered grocery shopping assistant for a supermarket-style catalog. The app combines a FastAPI backend, a LangChain/LangGraph agent, semantic product and policy search, and a React dashboard that updates live as the assistant searches, compares, builds lists, and manages a cart.

## Features

- Chat-based grocery assistant with streaming responses
- Product search, product detail lookup, cart updates, and shopping list generation
- Recipe search, recipe details, and recipe-to-shopping-list conversion
- Review summaries, recommendations, product comparisons, allergen checks, and nutrition analysis
- Store policy Q&A using retrieval over local markdown policy documents
- Session-scoped cart and shopping list state
- Seeded demo catalog, recipes, reviews, user preferences, purchase history, and policies

## Tech Stack

**Backend**

- Python 3.12
- FastAPI
- SQLModel / SQLAlchemy
- SQLite by default
- LangChain, LangGraph, and `langchain-openai`
- OpenAI chat and embedding models
- NumPy-backed in-memory cosine similarity indexes

**Frontend**

- React 19
- TypeScript
- Vite
- Tailwind CSS
- Zustand
- Recharts
- React Markdown

## Architecture

```mermaid
flowchart LR
  User[User] --> UI[React + Vite frontend]
  UI -->|POST /api/chat| API[FastAPI chat endpoint]
  API -->|SSE stream| UI
  API --> Agent[LangGraph agent]
  Agent --> Tools[Shopping tools]
  Tools --> DB[(SQLModel database)]
  Tools --> Search[Product semantic search]
  Tools --> Policy[Policy RAG]
  Tools --> LLM[OpenAI-compatible LLM]
  Search --> Embeddings[OpenAI embeddings]
  Policy --> Embeddings
  DB --> Seed[Seeded products, recipes, reviews, carts, lists, policies]
```

### Backend Flow

1. `backend/main.py` creates the FastAPI app, configures CORS, initializes the database, seeds data, generates embeddings, and loads in-memory indexes at startup.
2. `backend/app/api/chat.py` exposes `POST /api/chat`, builds an agent input from the user message and `session_id`, and streams LangGraph events as server-sent events.
3. `backend/app/agent/graph.py` creates a LangChain agent with a LangGraph memory checkpointer.
4. `backend/app/agent/tools.py` contains the domain tools for search, cart, shopping lists, recipes, reviews, recommendations, allergens, nutrition, comparisons, personalized suggestions, and policy lookup.
5. `backend/app/services/search.py`, `embeddings.py`, and `policy_rag.py` provide semantic retrieval, LLM reranking, and policy question answering.
6. `backend/app/data/models.py` defines the persisted entities: products, categories, reviews, recipes, carts, shopping lists, user preferences, purchase history, product embeddings, and policy chunks.

### Frontend Flow

1. `frontend/src/hooks/useChat.ts` sends chat requests to `/api/chat` and reads the server-sent event stream.
2. Stream events are mapped into Zustand state in `frontend/src/store/appStore.ts`.
3. `frontend/src/components/chat` renders the conversation and streaming state.
4. `frontend/src/components/dashboard` renders product results, cart, shopping list, recipes, reviews, comparisons, allergen warnings, and nutrition analysis.
5. `frontend/vite.config.ts` proxies `/api` to `http://localhost:8000` during local development.

## Project Structure

```text
backend/
  main.py                    FastAPI app entrypoint
  config.py                  Environment-backed settings
  app/
    agent/                   LangGraph agent, tools, system prompt
    api/                     FastAPI routes
    data/                    SQLModel models, seed data, policy docs
    llm/                     LLM client factory
    models/                  Pydantic request/state models
    services/                Search, embeddings, RAG, enrichment logic

frontend/
  src/
    components/chat/         Chat UI
    components/dashboard/    Shopping assistant dashboard UI
    components/shared/       Shared layout/loading components
    hooks/                   Chat streaming hook
    store/                   Zustand app state
    types/                   Shared TypeScript types
  vite.config.ts             Dev proxy and Vite config
```

## Requirements

- Python 3.12
- Node.js and npm
- An OpenAI-compatible API key for chat completions and embeddings

## Environment

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_api_key_here

# Optional
OPENAI_BASE_URL=
DATABASE_URL=sqlite:////tmp/shopping_agent.db
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=4096
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIM=1536
SEARCH_TOP_K=20
RERANK_TOP_N=10
SEED_DATA=true
```

`DATABASE_URL` defaults to `/tmp/shopping_agent.db`. On first startup, the backend creates tables, seeds demo data, generates product and policy embeddings, and loads the in-memory indexes.

## Setup

### Backend

Using `uv`:

```bash
uv sync
uv run uvicorn backend.main:app --reload --port 8000
```

Or using `pip`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the Vite dev URL, usually:

```text
http://localhost:5173
```

## API

### Health Check

```http
GET /api/health
```

Returns:

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### Chat

```http
POST /api/chat
Content-Type: application/json
```

Request:

```json
{
  "message": "Find healthy breakfast options under $10",
  "session_id": "client-generated-session-id"
}
```

Response is streamed as server-sent events. Event payloads include:

- `token`: assistant response text
- `reasoning`: model reasoning chunks when provided by the model
- `status`: current tool status label
- `product_results`, `product_detail`, `cart_update`, `list_update`
- `recipe_results`, `recipe_detail`
- `review_summary`, `recommendations`, `comparison_update`
- `allergen_warning`, `nutrition_analysis`, `policy_answer`
- `done` or `error`

## Agent Tools

The agent can call these backend tools:

- `search_products`
- `get_product_details`
- `add_to_cart`
- `remove_from_cart`
- `view_cart`
- `generate_shopping_list`
- `view_shopping_list`
- `search_recipes`
- `get_recipe_details`
- `recipe_to_shopping_list`
- `get_review_summary`
- `get_recommendations`
- `check_allergens`
- `get_nutrition_analysis`
- `compare_products`
- `cook_with_ingredients`
- `get_personalized_recommendations`
- `lookup_policy`

## Data and Retrieval

- Product and policy embeddings are stored in the SQL database as JSON vectors.
- Product search embeds the query, retrieves candidates from an in-memory vector index, applies filters, and optionally reranks with the LLM.
- Policy Q&A chunks markdown files from `backend/app/data/policies`, embeds them, retrieves relevant chunks, and asks the LLM to answer using only the retrieved policy context.
- If embedding search is unavailable for product matching, the backend falls back to substring matching.

## Development Notes

- The frontend assumes the backend is running on `localhost:8000`; Vite proxies `/api` to that backend.
- CORS defaults to `http://localhost:5173` and can be changed with `CORS_ORIGINS` in backend settings.
- Cart and shopping list state are scoped by the frontend-generated `session_id`.
- Startup can take longer the first time because product and policy embeddings are generated.
- The database can be reset by deleting the SQLite file configured by `DATABASE_URL`.

## Build

```bash
cd frontend
npm run build
```

The production frontend bundle is written to `frontend/dist`.
