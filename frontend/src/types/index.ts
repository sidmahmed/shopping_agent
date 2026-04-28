export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  reasoning?: string;
  timestamp: number;
}

export interface Product {
  id: number;
  name: string;
  brand: string;
  category: string;
  description: string;
  price: number;
  unit: string;
  in_stock: boolean;
  tags: string[];
  allergens: string[];
  calories_per_serving: number | null;
  protein_g: number | null;
  fat_g: number | null;
  carbs_g: number | null;
  fiber_g: number | null;
  sugar_g: number | null;
  sodium_mg: number | null;
  health_score: number | null;
  popularity_score: number | null;
  image_url: string;
  average_rating?: number;
  review_count?: number;
}

export interface ProductSearchResult {
  summary: string;
  products: Product[];
  total_found: number;
}

export interface CartItem {
  product_id: number;
  product_name: string;
  quantity: number;
  unit_price: number;
  unit: string;
  line_total: number;
}

export interface CartSummary {
  summary: string;
  items: CartItem[];
  total_items: number;
  subtotal: number;
}

export interface ShoppingListItem {
  name: string;
  quantity: number;
  unit: string;
  category: string;
  estimated_price: number | null;
  product_id: number | null;
  checked: boolean;
}

export interface ShoppingList {
  summary: string;
  list_id: number;
  name: string;
  items: ShoppingListItem[];
  estimated_total: number;
  status: string;
  budget_limit: number | null;
}

export interface Recipe {
  id: number;
  name: string;
  description?: string;
  cuisine: string;
  difficulty: string;
  total_time_min: number;
  servings: number;
  ingredients?: { name: string; quantity: number; unit: string; in_catalog?: boolean }[];
  instructions?: string[];
  estimated_cost?: number;
  tags: string[];
  image_url?: string;
}

export interface RecipeMatch {
  name: string;
  cuisine: string;
  difficulty: string;
  total_time_min: number;
  match_pct: number;
  missing_ingredients: { name: string; estimated_cost: number | null }[];
  total_missing_cost: number;
}

export interface ReviewSummary {
  summary: string;
  product_name: string;
  average_rating: number;
  total_reviews: number;
  pros: string[];
  cons: string[];
  rating_distribution: Record<number, number>;
  sentiment: string;
}

export interface ComparisonResult {
  summary: string;
  products: Product[];
  best_value: string;
  healthiest: string;
  highest_rated: string;
  verdict: string;
}

export interface AllergenWarning {
  product_name: string;
  allergens: string[];
  severity: string;
}

export interface NutritionProduct {
  name: string;
  calories: number | null;
  protein_g: number | null;
  fat_g: number | null;
  carbs_g: number | null;
  fiber_g: number | null;
  sugar_g: number | null;
  sodium_mg: number | null;
  health_score: number | null;
  verdict: string;
}

export type TabType = "list" | "cart" | "products" | "recipes" | "reviews";
