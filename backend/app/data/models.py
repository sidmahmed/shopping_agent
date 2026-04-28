from sqlmodel import SQLModel, Field, Relationship


class Category(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    display_order: int = 0
    icon: str = ""

    products: list["Product"] = Relationship(back_populates="category")


class Product(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    brand: str = ""
    category_id: int = Field(foreign_key="category.id")
    description: str = ""
    price: float = 0.0
    unit: str = "each"
    weight_grams: float | None = None
    image_url: str = ""
    in_stock: bool = True
    tags: str = ""
    calories_per_serving: float | None = None
    protein_g: float | None = None
    fat_g: float | None = None
    carbs_g: float | None = None
    fiber_g: float | None = None
    sugar_g: float | None = None
    sodium_mg: float | None = None
    allergens: str = ""
    health_score: float | None = None
    popularity_score: float | None = None

    category: Category | None = Relationship(back_populates="products")
    reviews: list["Review"] = Relationship(back_populates="product")
    recipe_ingredients: list["RecipeIngredient"] = Relationship(back_populates="product")


class Review(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    reviewer_name: str = ""
    rating: int = 5
    title: str = ""
    body: str = ""
    pros: str = ""
    cons: str = ""
    verified_purchase: bool = True
    created_at: str = ""

    product: Product | None = Relationship(back_populates="reviews")


class Recipe(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    description: str = ""
    cuisine: str = ""
    difficulty: str = "easy"
    prep_time_min: int = 0
    cook_time_min: int = 0
    servings: int = 4
    instructions: str = ""
    tags: str = ""
    image_url: str = ""

    ingredients: list["RecipeIngredient"] = Relationship(back_populates="recipe")


class RecipeIngredient(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    recipe_id: int = Field(foreign_key="recipe.id", index=True)
    product_id: int | None = Field(default=None, foreign_key="product.id")
    name: str = ""
    quantity: float = 1.0
    unit: str = ""
    optional: bool = False
    substitution_note: str = ""

    recipe: Recipe | None = Relationship(back_populates="ingredients")
    product: Product | None = Relationship(back_populates="recipe_ingredients")


class ShoppingList(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    name: str = "My Shopping List"
    status: str = "draft"
    created_at: str = ""
    budget_limit: float | None = None

    items: list["ShoppingListItem"] = Relationship(back_populates="shopping_list")


class ShoppingListItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    list_id: int = Field(foreign_key="shoppinglist.id", index=True)
    product_id: int | None = Field(default=None, foreign_key="product.id")
    name: str = ""
    quantity: float = 1.0
    unit: str = ""
    checked: bool = False
    category_name: str = ""
    estimated_price: float | None = None
    notes: str = ""

    shopping_list: ShoppingList | None = Relationship(back_populates="items")


class Cart(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, unique=True)
    status: str = "active"
    created_at: str = ""

    items: list["CartItem"] = Relationship(back_populates="cart")


class CartItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    cart_id: int = Field(foreign_key="cart.id", index=True)
    product_id: int = Field(foreign_key="product.id")
    quantity: float = 1.0
    added_via: str = "chat"

    cart: Cart | None = Relationship(back_populates="items")


class UserPreference(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    dietary_restrictions: str = ""
    allergens: str = ""
    budget_preference: str = "moderate"
    favorite_cuisines: str = ""
    household_size: int = 2


class PurchaseHistory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    product_id: int = Field(foreign_key="product.id")
    quantity: float = 1.0
    purchased_at: str = ""
    price_paid: float = 0.0


class ProductEmbedding(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", unique=True, index=True)
    text: str = ""
    embedding_json: str = ""


class PolicyChunk(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    source_file: str = ""
    policy_area: str = ""
    chunk_index: int = 0
    text: str = ""
    embedding_json: str = ""
