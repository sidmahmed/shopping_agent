import { useCallback } from "react";
import { useAppStore } from "../store/appStore";

export function useChat() {
  const sessionId = useAppStore((s) => s.sessionId);
  const addMessage = useAppStore((s) => s.addMessage);
  const setStreaming = useAppStore((s) => s.setStreaming);
  const setStreamingContent = useAppStore((s) => s.setStreamingContent);
  const setReasoningContent = useAppStore((s) => s.setReasoningContent);
  const setToolStatus = useAppStore((s) => s.setToolStatus);
  const setSearchResults = useAppStore((s) => s.setSearchResults);
  const setSelectedProduct = useAppStore((s) => s.setSelectedProduct);
  const setRecommendations = useAppStore((s) => s.setRecommendations);
  const setCart = useAppStore((s) => s.setCart);
  const setShoppingList = useAppStore((s) => s.setShoppingList);
  const setNeedsListReview = useAppStore((s) => s.setNeedsListReview);
  const setRecipeResults = useAppStore((s) => s.setRecipeResults);
  const setSelectedRecipe = useAppStore((s) => s.setSelectedRecipe);
  const setReviewSummary = useAppStore((s) => s.setReviewSummary);
  const setComparison = useAppStore((s) => s.setComparison);
  const setAllergenWarnings = useAppStore((s) => s.setAllergenWarnings);
  const setNutritionAnalysis = useAppStore((s) => s.setNutritionAnalysis);
  const setActiveTab = useAppStore((s) => s.setActiveTab);

  const sendMessage = useCallback(
    async (message: string) => {
      addMessage({
        id: crypto.randomUUID(),
        role: "user",
        content: message,
        timestamp: Date.now(),
      });
      setStreaming(true);
      setStreamingContent("");
      setReasoningContent("");

      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, session_id: sessionId }),
      });

      if (!response.body) {
        setStreaming(false);
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let assistantContent = "";
      let reasoningContent = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const event = JSON.parse(line.slice(6));
            switch (event.type) {
              case "token":
                assistantContent += event.content;
                setStreamingContent(assistantContent);
                break;
              case "reasoning":
                reasoningContent += event.content;
                setReasoningContent(reasoningContent);
                break;
              case "status":
                setToolStatus(event.content);
                break;
              case "product_results":
                setSearchResults(event.data);
                setActiveTab("products");
                break;
              case "product_detail":
                if (event.data?.product) {
                  setSelectedProduct(event.data.product);
                }
                setActiveTab("products");
                break;
              case "cart_update":
                setCart(event.data);
                setActiveTab("cart");
                break;
              case "list_update":
                setShoppingList(event.data);
                setActiveTab("list");
                break;
              case "list_generated":
                setNeedsListReview(true);
                break;
              case "recipe_results":
                if (event.data?.recipes) {
                  setRecipeResults(event.data.recipes);
                }
                setActiveTab("recipes");
                break;
              case "recipe_detail":
                if (event.data?.recipe) {
                  setSelectedRecipe(event.data.recipe);
                }
                setActiveTab("recipes");
                break;
              case "review_summary":
                setReviewSummary(event.data);
                setActiveTab("reviews");
                break;
              case "recommendations":
                if (event.data?.products) {
                  setRecommendations(event.data.products);
                }
                setActiveTab("products");
                break;
              case "comparison_update":
                setComparison(event.data);
                setActiveTab("products");
                break;
              case "allergen_warning":
                if (event.data?.warnings) {
                  setAllergenWarnings(event.data.warnings);
                }
                break;
              case "nutrition_analysis":
                if (event.data?.products) {
                  setNutritionAnalysis(event.data.products);
                }
                break;
              case "error":
                console.error("SSE error:", event.content);
                break;
              case "done":
                break;
            }
          } catch {
            // skip malformed lines
          }
        }
      }

      if (assistantContent) {
        addMessage({
          id: crypto.randomUUID(),
          role: "assistant",
          content: assistantContent,
          reasoning: reasoningContent || undefined,
          timestamp: Date.now(),
        });
      }
      setStreamingContent("");
      setReasoningContent("");
      setToolStatus("");
      setStreaming(false);
    },
    [
      sessionId, addMessage, setStreaming, setStreamingContent, setReasoningContent,
      setToolStatus, setSearchResults, setSelectedProduct, setRecommendations,
      setCart, setShoppingList, setNeedsListReview, setRecipeResults, setSelectedRecipe,
      setReviewSummary, setComparison, setAllergenWarnings, setNutritionAnalysis, setActiveTab,
    ]
  );

  return { sendMessage };
}
