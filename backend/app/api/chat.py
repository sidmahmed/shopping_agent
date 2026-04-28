import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from backend.app.agent.graph import build_agent
from backend.app.models.chat import ChatRequest

router = APIRouter(tags=["chat"])

STATUS_LABELS = {
    "search_products": "Searching products...",
    "get_product_details": "Looking up product details...",
    "add_to_cart": "Adding to cart...",
    "remove_from_cart": "Updating cart...",
    "view_cart": "Loading cart...",
    "generate_shopping_list": "Building your shopping list...",
    "view_shopping_list": "Loading shopping list...",
    "search_recipes": "Finding recipes...",
    "get_recipe_details": "Loading recipe...",
    "recipe_to_shopping_list": "Converting recipe to shopping list...",
    "get_review_summary": "Summarizing reviews...",
    "get_recommendations": "Finding recommendations...",
    "check_allergens": "Checking allergens...",
    "get_nutrition_analysis": "Analyzing nutrition...",
    "compare_products": "Comparing products...",
    "cook_with_ingredients": "Finding recipes for your ingredients...",
    "get_personalized_recommendations": "Getting personalized suggestions...",
    "lookup_policy": "Looking up store policy...",
}

TOOL_EVENT_MAP = {
    "search_products": "product_results",
    "get_product_details": "product_detail",
    "add_to_cart": "cart_update",
    "remove_from_cart": "cart_update",
    "view_cart": "cart_update",
    "generate_shopping_list": "list_update",
    "view_shopping_list": "list_update",
    "search_recipes": "recipe_results",
    "get_recipe_details": "recipe_detail",
    "recipe_to_shopping_list": "list_update",
    "get_review_summary": "review_summary",
    "get_recommendations": "recommendations",
    "check_allergens": "allergen_warning",
    "get_nutrition_analysis": "nutrition_analysis",
    "compare_products": "comparison_update",
    "cook_with_ingredients": "recipe_results",
    "get_personalized_recommendations": "recommendations",
    "lookup_policy": "policy_answer",
}


def sse(event_type: str, content: str) -> str:
    payload = json.dumps({"type": event_type, "content": content})
    return f"data: {payload}\n\n"


def sse_data(event_type: str, data) -> str:
    payload = json.dumps({"type": event_type, "data": data})
    return f"data: {payload}\n\n"


@router.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    agent = build_agent()
    config = {"configurable": {"thread_id": request.session_id}}
    input_state = {
        "messages": [{"role": "user", "content": request.message}],
        "session_id": request.session_id,
    }

    async def event_stream():
        try:
            active_tool_calls = 0

            async for event in agent.astream_events(
                input_state,
                config=config,
                version="v2",
                exclude_tags=["internal_llm"],
            ):
                kind = event.get("event", "")

                if kind == "on_chat_model_stream":
                    if active_tool_calls:
                        continue

                    chunk = event.get("data", {}).get("chunk")
                    content = chunk.content if chunk else None

                    if isinstance(content, list):
                        for block in content:
                            if isinstance(block, dict):
                                if block.get("type") == "thinking":
                                    yield sse("reasoning", block.get("thinking", ""))
                                elif block.get("type") == "text":
                                    text = block.get("text", "")
                                    if text:
                                        yield sse("token", text)
                    elif isinstance(content, str) and content:
                        yield sse("token", content)

                elif kind == "on_tool_start":
                    active_tool_calls += 1
                    tool_name = event.get("name", "")
                    label = STATUS_LABELS.get(tool_name, "")
                    if label:
                        yield sse("status", label)

                elif kind == "on_tool_end":
                    active_tool_calls = max(0, active_tool_calls - 1)
                    yield sse("status", "")
                    tool_name = event.get("name", "")
                    event_type = TOOL_EVENT_MAP.get(tool_name)
                    if event_type:
                        output = event.get("data", {}).get("output", "")
                        # LangGraph astream_events v2 wraps output in ToolMessage
                        if hasattr(output, "content"):
                            output = output.content
                        try:
                            data = json.loads(output) if isinstance(output, str) else output
                            yield sse_data(event_type, data)
                            if tool_name == "generate_shopping_list":
                                yield sse("list_generated", "")
                        except (json.JSONDecodeError, TypeError):
                            pass

            yield sse("done", "")
        except Exception as e:
            yield sse("error", str(e))

    return StreamingResponse(event_stream(), media_type="text/event-stream")
