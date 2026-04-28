import { useState } from "react";
import { useChat } from "../../hooks/useChat";
import type { Recipe } from "../../types";

const DIFFICULTY_COLORS: Record<string, string> = {
  easy: "bg-green-100 text-green-700",
  medium: "bg-amber-100 text-amber-700",
  hard: "bg-red-100 text-red-700",
};

export function RecipeCard({ recipe }: { recipe: Recipe }) {
  const hasDetails = !!(recipe.ingredients && recipe.ingredients.length > 0);
  const [expanded, setExpanded] = useState(hasDetails);
  const [detailsRequested, setDetailsRequested] = useState(false);
  const { sendMessage } = useChat();

  const handleToggle = () => {
    if (!expanded && !hasDetails && !detailsRequested) {
      setDetailsRequested(true);
      sendMessage(`Show me the full details for ${recipe.name}`);
    }
    setExpanded(!expanded);
  };

  return (
    <div className="border border-gray-200 rounded-lg p-3">
      <div
        className="cursor-pointer"
        onClick={handleToggle}
      >
        <div className="flex items-start justify-between">
          <h3 className="font-medium text-sm text-gray-900">{recipe.name}</h3>
          <span className="text-xs text-gray-400 shrink-0 ml-2">
            {expanded ? "▲" : "▼"}
          </span>
        </div>
        {recipe.description && (
          <p className="text-xs text-gray-500 mt-0.5">{recipe.description}</p>
        )}
        <div className="flex items-center gap-2 mt-2 flex-wrap">
          <span className="px-1.5 py-0.5 text-[10px] rounded-full bg-blue-100 text-blue-700">
            {recipe.cuisine}
          </span>
          <span
            className={`px-1.5 py-0.5 text-[10px] rounded-full ${
              DIFFICULTY_COLORS[recipe.difficulty] || "bg-gray-100 text-gray-600"
            }`}
          >
            {recipe.difficulty}
          </span>
          <span className="text-xs text-gray-500">
            {recipe.total_time_min} min
          </span>
          <span className="text-xs text-gray-500">
            {recipe.servings} servings
          </span>
          {recipe.estimated_cost != null && (
            <span className="text-xs font-medium text-gray-700">
              ~${recipe.estimated_cost.toFixed(2)}
            </span>
          )}
        </div>
      </div>

      {expanded && (
        <div className="mt-3 pt-3 border-t border-gray-100">
          {hasDetails ? (
            <>
              <h4 className="text-xs font-semibold text-gray-600 mb-1">
                Ingredients
              </h4>
              <ul className="text-xs text-gray-700 space-y-0.5">
                {recipe.ingredients!.map((ing, i) => (
                  <li key={i} className="flex items-center gap-1">
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        ing.in_catalog ? "bg-green-400" : "bg-gray-300"
                      }`}
                    />
                    {ing.quantity} {ing.unit} {ing.name}
                  </li>
                ))}
              </ul>
              {recipe.instructions && (
                <>
                  <h4 className="text-xs font-semibold text-gray-600 mt-3 mb-1">
                    Instructions
                  </h4>
                  <ol className="text-xs text-gray-700 space-y-1 list-decimal list-inside">
                    {recipe.instructions.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                </>
              )}
            </>
          ) : (
            <p className="text-xs text-gray-400 italic">Loading recipe details...</p>
          )}
        </div>
      )}

      <button
        onClick={() =>
          sendMessage(
            `Add ingredients for ${recipe.name} to my shopping list`
          )
        }
        className="w-full mt-2 px-3 py-1.5 text-xs font-medium bg-green-600 text-white rounded hover:bg-green-700 transition-colors"
      >
        Add to Shopping List
      </button>
    </div>
  );
}
