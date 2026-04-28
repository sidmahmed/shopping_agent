import { useAppStore } from "../../store/appStore";
import { useChat } from "../../hooks/useChat";
import { BudgetMeter } from "./BudgetMeter";

export function ShoppingListView() {
  const shoppingList = useAppStore((s) => s.shoppingList);
  const { sendMessage } = useChat();

  if (!shoppingList || shoppingList.items.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400">
        <div className="text-center">
          <p className="text-3xl mb-2">📝</p>
          <p className="text-sm">No shopping list yet. Ask me to create one!</p>
        </div>
      </div>
    );
  }

  const grouped: Record<string, typeof shoppingList.items> = {};
  for (const item of shoppingList.items) {
    const cat = item.category || "Other";
    if (!grouped[cat]) grouped[cat] = [];
    grouped[cat].push(item);
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-sm font-semibold text-gray-900">
            {shoppingList.name}
          </h2>
          <span
            className={`text-xs px-2 py-0.5 rounded-full ${
              shoppingList.status === "draft"
                ? "bg-amber-100 text-amber-700"
                : "bg-green-100 text-green-700"
            }`}
          >
            {shoppingList.status}
          </span>
        </div>
        <button
          onClick={() =>
            sendMessage("Add all items from my shopping list to the cart")
          }
          className="px-3 py-1.5 text-xs font-medium bg-blue-600 text-white rounded hover:bg-blue-700"
        >
          Add All to Cart
        </button>
      </div>

      {shoppingList.budget_limit && (
        <div className="mb-3">
          <BudgetMeter
            current={shoppingList.estimated_total}
            budget={shoppingList.budget_limit}
          />
        </div>
      )}

      {Object.entries(grouped).map(([category, items]) => (
        <div key={category} className="mb-4">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
            {category}
          </h3>
          <div className="space-y-1">
            {items.map((item, i) => (
              <div
                key={i}
                className="flex items-center justify-between py-1.5 px-2 rounded hover:bg-gray-50"
              >
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={item.checked}
                    readOnly
                    className="w-4 h-4 rounded border-gray-300"
                  />
                  <span
                    className={`text-sm ${
                      item.checked
                        ? "line-through text-gray-400"
                        : "text-gray-900"
                    }`}
                  >
                    {item.name}
                  </span>
                  <span className="text-xs text-gray-400">
                    {item.quantity} {item.unit}
                  </span>
                </div>
                {item.estimated_price != null && (
                  <span className="text-xs text-gray-500">
                    ${item.estimated_price.toFixed(2)}
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      ))}

      <div className="mt-3 pt-3 border-t border-gray-200 flex items-center justify-between">
        <span className="text-sm text-gray-500">
          {shoppingList.items.length} items
        </span>
        <span className="text-sm font-semibold text-gray-900">
          Est. Total: ${shoppingList.estimated_total.toFixed(2)}
        </span>
      </div>
    </div>
  );
}
