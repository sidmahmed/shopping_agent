import { useAppStore } from "../../store/appStore";
import { ShoppingListView } from "./ShoppingListView";
import { CartSummary } from "./CartSummary";
import { ProductGrid } from "./ProductGrid";
import { RecipeCard } from "./RecipeCard";
import { ReviewSummaryCard } from "./ReviewSummaryCard";
import { ComparisonTable } from "./ComparisonTable";
import type { TabType } from "../../types";

const TABS: { key: TabType; label: string }[] = [
  { key: "list", label: "Shopping List" },
  { key: "cart", label: "Cart" },
  { key: "products", label: "Products" },
  { key: "recipes", label: "Recipes" },
  { key: "reviews", label: "Reviews" },
];

export function DashboardPanel() {
  const activeTab = useAppStore((s) => s.activeTab);
  const setActiveTab = useAppStore((s) => s.setActiveTab);
  const searchResults = useAppStore((s) => s.searchResults);
  const recommendations = useAppStore((s) => s.recommendations);
  const recipeResults = useAppStore((s) => s.recipeResults);
  const selectedRecipe = useAppStore((s) => s.selectedRecipe);
  const comparison = useAppStore((s) => s.comparison);

  return (
    <div className="flex flex-col h-full">
      <div className="flex border-b border-gray-200 shrink-0">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-4 py-2.5 text-xs font-medium transition-colors ${
              activeTab === tab.key
                ? "text-blue-600 border-b-2 border-blue-600"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {activeTab === "list" && <ShoppingListView />}

        {activeTab === "cart" && <CartSummary />}

        {activeTab === "products" && (
          <div className="space-y-6">
            {comparison && <ComparisonTable />}
            {searchResults && searchResults.products.length > 0 && (
              <ProductGrid
                title="Search Results"
                products={searchResults.products}
              />
            )}
            {recommendations.length > 0 && (
              <ProductGrid
                title="Recommendations"
                products={recommendations}
              />
            )}
            {!searchResults &&
              recommendations.length === 0 &&
              !comparison && (
                <div className="flex items-center justify-center h-full text-gray-400">
                  <div className="text-center">
                    <p className="text-3xl mb-2">🔍</p>
                    <p className="text-sm">
                      Search for products to see results here.
                    </p>
                  </div>
                </div>
              )}
          </div>
        )}

        {activeTab === "recipes" && (
          <div className="space-y-3">
            {selectedRecipe && (
              <RecipeCard recipe={selectedRecipe} />
            )}
            {recipeResults
              .filter((r) => r.id !== selectedRecipe?.id)
              .map((r) => (
                <RecipeCard key={r.id} recipe={r} />
              ))}
            {!selectedRecipe && recipeResults.length === 0 && (
              <div className="flex items-center justify-center h-full text-gray-400">
                <div className="text-center">
                  <p className="text-3xl mb-2">👨‍🍳</p>
                  <p className="text-sm">
                    Ask about recipes to see suggestions here.
                  </p>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === "reviews" && <ReviewSummaryCard />}
      </div>
    </div>
  );
}
