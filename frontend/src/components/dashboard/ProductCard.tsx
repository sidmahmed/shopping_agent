import type { Product } from "../../types";
import { useChat } from "../../hooks/useChat";
import { NutritionBadge } from "./NutritionBadge";

const TAG_COLORS: Record<string, string> = {
  organic: "bg-green-100 text-green-700",
  vegan: "bg-emerald-100 text-emerald-700",
  "gluten-free": "bg-purple-100 text-purple-700",
  "high-protein": "bg-blue-100 text-blue-700",
  "low-calorie": "bg-teal-100 text-teal-700",
  "dairy-free": "bg-violet-100 text-violet-700",
  healthy: "bg-green-100 text-green-700",
  premium: "bg-amber-100 text-amber-700",
};

export function ProductCard({ product }: { product: Product }) {
  const { sendMessage } = useChat();

  return (
    <div className="border border-gray-200 rounded-lg p-3 hover:shadow-md transition-shadow relative">
      {product.health_score != null && (
        <div className="absolute top-2 right-2">
          <NutritionBadge score={product.health_score} />
        </div>
      )}

      <h3 className="font-medium text-sm text-gray-900 pr-10">
        {product.name}
      </h3>
      <p className="text-xs text-gray-500 mb-1">{product.brand}</p>

      <div className="flex items-baseline gap-1 mb-2">
        <span className="text-lg font-semibold text-gray-900">
          ${product.price.toFixed(2)}
        </span>
        <span className="text-xs text-gray-500">/ {product.unit}</span>
      </div>

      <div className="flex items-center gap-2 mb-2">
        <span
          className={`w-2 h-2 rounded-full ${
            product.in_stock ? "bg-green-500" : "bg-red-500"
          }`}
        />
        <span className="text-xs text-gray-500">
          {product.in_stock ? "In Stock" : "Out of Stock"}
        </span>
      </div>

      {product.tags.length > 0 && (
        <div className="flex flex-wrap gap-1 mb-2">
          {product.tags.slice(0, 3).map((tag) => (
            <span
              key={tag}
              className={`px-1.5 py-0.5 text-[10px] rounded-full ${
                TAG_COLORS[tag] || "bg-gray-100 text-gray-600"
              }`}
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      {product.allergens && product.allergens.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded px-2 py-1 mb-2">
          <span className="text-[10px] text-red-700">
            Contains: {product.allergens.join(", ")}
          </span>
        </div>
      )}

      <button
        onClick={() =>
          sendMessage(`Add ${product.name} to my cart`)
        }
        disabled={!product.in_stock}
        className="w-full mt-1 px-3 py-1.5 text-xs font-medium bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
      >
        {product.in_stock ? "Add to Cart" : "Unavailable"}
      </button>
    </div>
  );
}
