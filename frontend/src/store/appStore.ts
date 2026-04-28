import { create } from "zustand";
import type {
  ChatMessage,
  Product,
  ProductSearchResult,
  CartSummary,
  ShoppingList,
  Recipe,
  ReviewSummary,
  ComparisonResult,
  AllergenWarning,
  NutritionProduct,
  TabType,
} from "../types";

interface AppState {
  sessionId: string;

  messages: ChatMessage[];
  isStreaming: boolean;
  streamingContent: string;
  reasoningContent: string;
  toolStatus: string;

  searchResults: ProductSearchResult | null;
  selectedProduct: Product | null;
  recommendations: Product[];

  cart: CartSummary | null;

  shoppingList: ShoppingList | null;
  needsListReview: boolean;

  recipeResults: Recipe[];
  selectedRecipe: Recipe | null;

  reviewSummary: ReviewSummary | null;

  comparison: ComparisonResult | null;
  allergenWarnings: AllergenWarning[];
  nutritionAnalysis: NutritionProduct[] | null;

  activeTab: TabType;

  addMessage: (msg: ChatMessage) => void;
  setStreaming: (v: boolean) => void;
  setStreamingContent: (v: string) => void;
  setReasoningContent: (v: string) => void;
  setToolStatus: (v: string) => void;
  setSearchResults: (v: ProductSearchResult | null) => void;
  setSelectedProduct: (v: Product | null) => void;
  setRecommendations: (v: Product[]) => void;
  setCart: (v: CartSummary | null) => void;
  setShoppingList: (v: ShoppingList | null) => void;
  setNeedsListReview: (v: boolean) => void;
  setRecipeResults: (v: Recipe[]) => void;
  setSelectedRecipe: (v: Recipe | null) => void;
  setReviewSummary: (v: ReviewSummary | null) => void;
  setComparison: (v: ComparisonResult | null) => void;
  setAllergenWarnings: (v: AllergenWarning[]) => void;
  setNutritionAnalysis: (v: NutritionProduct[] | null) => void;
  setActiveTab: (v: TabType) => void;
  resetSession: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  sessionId: crypto.randomUUID(),

  messages: [],
  isStreaming: false,
  streamingContent: "",
  reasoningContent: "",
  toolStatus: "",

  searchResults: null,
  selectedProduct: null,
  recommendations: [],

  cart: null,

  shoppingList: null,
  needsListReview: false,

  recipeResults: [],
  selectedRecipe: null,

  reviewSummary: null,

  comparison: null,
  allergenWarnings: [],
  nutritionAnalysis: null,

  activeTab: "products",

  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  setStreaming: (v) => set({ isStreaming: v }),
  setStreamingContent: (v) => set({ streamingContent: v }),
  setReasoningContent: (v) => set({ reasoningContent: v }),
  setToolStatus: (v) => set({ toolStatus: v }),
  setSearchResults: (v) => set({ searchResults: v }),
  setSelectedProduct: (v) => set({ selectedProduct: v }),
  setRecommendations: (v) => set({ recommendations: v }),
  setCart: (v) => set({ cart: v }),
  setShoppingList: (v) => set({ shoppingList: v }),
  setNeedsListReview: (v) => set({ needsListReview: v }),
  setRecipeResults: (v) => set({ recipeResults: v }),
  setSelectedRecipe: (v) => set({ selectedRecipe: v }),
  setReviewSummary: (v) => set({ reviewSummary: v }),
  setComparison: (v) => set({ comparison: v }),
  setAllergenWarnings: (v) => set({ allergenWarnings: v }),
  setNutritionAnalysis: (v) => set({ nutritionAnalysis: v }),
  setActiveTab: (v) => set({ activeTab: v }),
  resetSession: () =>
    set({
      sessionId: crypto.randomUUID(),
      messages: [],
      isStreaming: false,
      streamingContent: "",
      reasoningContent: "",
      toolStatus: "",
      searchResults: null,
      selectedProduct: null,
      recommendations: [],
      cart: null,
      shoppingList: null,
      needsListReview: false,
      recipeResults: [],
      selectedRecipe: null,
      reviewSummary: null,
      comparison: null,
      allergenWarnings: [],
      nutritionAnalysis: null,
      activeTab: "products",
    }),
}));
