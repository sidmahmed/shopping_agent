import numpy as np
from sqlmodel import Session, select

from backend.app.data.models import (
    Category,
    Product,
    Review,
    Recipe,
    RecipeIngredient,
    ShoppingList,
    ShoppingListItem,
    Cart,
    CartItem,
    UserPreference,
    PurchaseHistory,
)


def seed_if_empty(engine):
    with Session(engine) as session:
        if session.exec(select(Category)).first():
            return
        _seed_all(session)


def _seed_all(session: Session):
    rng = np.random.default_rng(42)

    # --- Categories ---
    categories_data = [
        ("Produce", 1, "🥬"),
        ("Dairy & Eggs", 2, "🥛"),
        ("Meat & Seafood", 3, "🥩"),
        ("Bakery", 4, "🍞"),
        ("Pantry & Dry Goods", 5, "🫙"),
        ("Frozen Foods", 6, "🧊"),
        ("Beverages", 7, "🥤"),
        ("Snacks & Confectionery", 8, "🍿"),
    ]
    categories = {}
    for name, order, icon in categories_data:
        cat = Category(name=name, display_order=order, icon=icon)
        session.add(cat)
        session.flush()
        categories[name] = cat

    # --- Products ---
    products_raw = [
        # Produce
        ("Organic Bananas", "Nature's Best", "Produce", "Sweet ripe organic bananas", 0.79, "lb", 118, 1.3, 0.4, 27.0, 3.1, 14.4, 1.0, "", "organic,fruit", 75),
        ("Red Apples", "Honeycrisp Farms", "Produce", "Crisp and juicy red apples", 1.99, "lb", 95, 0.5, 0.3, 25.0, 4.4, 19.0, 2.0, "", "fruit", 70),
        ("Baby Spinach", "Green Valley", "Produce", "Pre-washed baby spinach leaves", 3.49, "5oz bag", 7, 0.9, 0.1, 1.1, 0.7, 0.1, 24.0, "", "organic,leafy-green,low-calorie", 92),
        ("Avocados", "Cal-Mex", "Produce", "Ripe Hass avocados", 1.50, "each", 234, 2.9, 21.0, 12.0, 10.0, 1.0, 11.0, "", "keto,healthy-fat", 80),
        ("Broccoli Crowns", "Farm Fresh", "Produce", "Fresh broccoli crowns", 2.29, "lb", 55, 3.7, 0.6, 11.0, 5.1, 2.2, 47.0, "", "low-calorie,high-fiber", 90),
        ("Roma Tomatoes", "Sunripe", "Produce", "Vine-ripened roma tomatoes", 1.79, "lb", 35, 1.6, 0.4, 7.0, 2.0, 5.0, 9.0, "", "low-calorie", 78),
        ("Sweet Potatoes", "Harvest Gold", "Produce", "Orange-fleshed sweet potatoes", 1.29, "lb", 103, 2.0, 0.1, 24.0, 3.8, 7.4, 41.0, "", "high-fiber,root-vegetable", 82),
        ("Fresh Blueberries", "Berry Best", "Produce", "Plump fresh blueberries", 4.99, "pint", 84, 1.1, 0.5, 21.0, 3.6, 15.0, 1.0, "", "organic,antioxidant,fruit", 85),
        ("Lemons", "Citrus Grove", "Produce", "Fresh juicy lemons", 0.69, "each", 17, 0.6, 0.2, 5.4, 1.6, 1.5, 1.0, "", "fruit,citrus", 76),
        ("Mixed Bell Peppers", "Rainbow Farms", "Produce", "Red, yellow, and green bell peppers 3-pack", 3.99, "3-pack", 31, 1.0, 0.3, 6.0, 2.1, 4.2, 4.0, "", "low-calorie,vitamin-c", 83),
        # Dairy & Eggs
        ("Whole Milk", "Meadow Fresh", "Dairy & Eggs", "Vitamin D whole milk", 4.29, "gallon", 149, 8.0, 8.0, 12.0, 0.0, 12.0, 105.0, "dairy", "staple", 55),
        ("Greek Yogurt", "Olympus", "Dairy & Eggs", "Plain non-fat Greek yogurt", 5.49, "32oz", 100, 17.0, 0.7, 6.0, 0.0, 6.0, 56.0, "dairy", "high-protein,probiotic", 88),
        ("Cheddar Cheese Block", "Valley Gold", "Dairy & Eggs", "Sharp cheddar cheese block", 4.99, "8oz", 113, 7.0, 9.0, 0.4, 0.0, 0.1, 176.0, "dairy", "cheese", 45),
        ("Large Eggs Dozen", "Happy Hens", "Dairy & Eggs", "Grade A large eggs, cage-free", 3.99, "dozen", 72, 6.0, 5.0, 0.4, 0.0, 0.4, 71.0, "eggs", "cage-free,staple", 65),
        ("Unsalted Butter", "Creamery Best", "Dairy & Eggs", "Grade AA unsalted butter", 4.49, "lb", 102, 0.1, 12.0, 0.0, 0.0, 0.0, 2.0, "dairy", "baking", 30),
        ("Cream Cheese", "Philadelphia", "Dairy & Eggs", "Original cream cheese", 2.99, "8oz", 99, 2.0, 10.0, 1.0, 0.0, 1.0, 91.0, "dairy", "spread", 35),
        ("Shredded Mozzarella", "Bella Vita", "Dairy & Eggs", "Low-moisture part-skim mozzarella", 3.79, "8oz", 85, 6.0, 6.0, 1.0, 0.0, 0.3, 178.0, "dairy", "cheese,pizza", 48),
        ("Almond Milk", "Silk", "Dairy & Eggs", "Unsweetened vanilla almond milk", 3.99, "half-gal", 30, 1.0, 2.5, 1.0, 0.0, 0.0, 170.0, "nuts", "dairy-free,vegan,low-calorie", 80),
        ("Heavy Cream", "Dairy Pure", "Dairy & Eggs", "Ultra-pasteurized heavy whipping cream", 3.49, "pint", 51, 0.4, 5.0, 0.4, 0.0, 0.4, 6.0, "dairy", "baking,cooking", 25),
        ("Cottage Cheese", "Breakstone", "Dairy & Eggs", "Low-fat cottage cheese", 3.29, "16oz", 98, 12.0, 2.3, 3.5, 0.0, 2.7, 364.0, "dairy", "high-protein,low-fat", 72),
        # Meat & Seafood
        ("Chicken Breast", "Perdue", "Meat & Seafood", "Boneless skinless chicken breast", 5.99, "lb", 165, 31.0, 3.6, 0.0, 0.0, 0.0, 74.0, "", "lean,high-protein,staple", 78),
        ("Ground Beef 80/20", "Angus Pride", "Meat & Seafood", "Ground beef 80% lean 20% fat", 6.49, "lb", 254, 17.0, 20.0, 0.0, 0.0, 0.0, 75.0, "", "staple", 40),
        ("Atlantic Salmon Fillet", "Ocean Catch", "Meat & Seafood", "Fresh Atlantic salmon fillet", 11.99, "lb", 208, 20.0, 13.0, 0.0, 0.0, 0.0, 59.0, "fish", "omega-3,high-protein", 85),
        ("Pork Tenderloin", "Farmland", "Meat & Seafood", "Whole pork tenderloin", 5.49, "lb", 143, 26.0, 3.5, 0.0, 0.0, 0.0, 57.0, "", "lean,high-protein", 72),
        ("Ground Turkey", "Butterball", "Meat & Seafood", "93% lean ground turkey", 5.29, "lb", 170, 21.0, 9.0, 0.0, 0.0, 0.0, 80.0, "", "lean,high-protein", 70),
        ("Applewood Bacon", "Oscar Mayer", "Meat & Seafood", "Applewood smoked bacon", 6.99, "12oz", 541, 37.0, 42.0, 1.3, 0.0, 0.0, 1717.0, "", "breakfast", 15),
        ("Frozen Shrimp", "Sea Best", "Meat & Seafood", "Large peeled deveined shrimp", 9.99, "lb", 99, 24.0, 0.3, 0.2, 0.0, 0.0, 111.0, "shellfish", "high-protein,low-calorie", 82),
        ("Italian Sausage Links", "Johnsonville", "Meat & Seafood", "Mild Italian pork sausage links", 5.79, "pack", 346, 14.0, 31.0, 2.0, 0.0, 1.0, 749.0, "", "grilling", 25),
        ("Deli Ham", "Boar's Head", "Meat & Seafood", "Smoked deli ham slices", 4.99, "8oz", 120, 18.0, 4.5, 2.0, 0.0, 1.0, 1050.0, "", "lunch-meat,sandwich", 40),
        ("Bone-in Ribeye", "Premium Cuts", "Meat & Seafood", "USDA Choice bone-in ribeye steak", 14.99, "lb", 291, 24.0, 21.0, 0.0, 0.0, 0.0, 58.0, "", "premium,grilling", 35),
        # Bakery
        ("Sourdough Bread", "Artisan Bakers", "Bakery", "Freshly baked sourdough loaf", 4.49, "loaf", 185, 7.0, 1.0, 36.0, 2.0, 3.0, 345.0, "gluten", "artisan,fresh", 50),
        ("Whole Wheat Tortillas", "Mission", "Bakery", "Soft whole wheat flour tortillas", 3.29, "pack", 130, 4.0, 3.0, 22.0, 3.0, 1.0, 340.0, "gluten", "whole-grain,high-fiber", 62),
        ("Butter Croissants 4pk", "La Boulangerie", "Bakery", "Flaky all-butter croissants", 4.99, "4-pack", 231, 5.0, 12.0, 26.0, 1.5, 5.0, 280.0, "gluten,dairy", "breakfast,indulgent", 28),
        ("Hamburger Buns", "Wonder", "Bakery", "Soft white hamburger buns 8-pack", 3.49, "8-pack", 120, 4.0, 1.5, 22.0, 1.0, 4.0, 210.0, "gluten", "staple,grilling", 42),
        ("Everything Bagels 6pk", "Thomas'", "Bakery", "Everything-seasoned bagels", 4.29, "6-pack", 270, 10.0, 2.0, 53.0, 2.0, 7.0, 490.0, "gluten,sesame", "breakfast", 40),
        ("French Baguette", "Artisan Bakers", "Bakery", "Crusty French baguette", 2.99, "each", 140, 5.0, 0.5, 28.0, 1.0, 1.5, 302.0, "gluten", "artisan,fresh", 48),
        ("Cinnamon Raisin Bread", "Pepperidge Farm", "Bakery", "Swirl cinnamon raisin bread", 4.29, "loaf", 80, 3.0, 1.5, 14.0, 1.0, 5.0, 100.0, "gluten", "breakfast,sweet", 45),
        ("English Muffins", "Thomas'", "Bakery", "Original English muffins 6-pack", 3.49, "6-pack", 132, 5.0, 1.0, 26.0, 2.0, 2.0, 264.0, "gluten", "breakfast,staple", 50),
        ("Dinner Rolls", "King's Hawaiian", "Bakery", "Sweet dinner rolls 12-pack", 3.99, "12-pack", 90, 3.0, 1.5, 16.0, 0.5, 6.0, 85.0, "gluten,dairy", "dinner,sweet", 38),
        ("Banana Nut Muffins", "Otis Spunkmeyer", "Bakery", "Large banana nut muffins 4-pack", 5.49, "4-pack", 420, 5.0, 20.0, 58.0, 1.0, 32.0, 350.0, "gluten,nuts,eggs", "breakfast,indulgent", 18),
        # Pantry & Dry Goods
        ("Basmati Rice", "Royal", "Pantry & Dry Goods", "Premium aged basmati rice", 4.99, "2lb bag", 210, 4.0, 0.5, 46.0, 0.6, 0.0, 1.0, "", "staple,gluten-free", 55),
        ("Spaghetti Pasta", "Barilla", "Pantry & Dry Goods", "Classic spaghetti pasta", 1.79, "lb", 200, 7.0, 1.0, 42.0, 2.0, 2.0, 0.0, "gluten", "staple,italian", 52),
        ("Extra Virgin Olive Oil", "Bertolli", "Pantry & Dry Goods", "Cold-pressed extra virgin olive oil", 8.99, "500ml", 120, 0.0, 14.0, 0.0, 0.0, 0.0, 0.0, "", "cooking,heart-healthy", 72),
        ("Canned Diced Tomatoes", "Hunt's", "Pantry & Dry Goods", "Diced tomatoes in juice", 1.49, "14oz", 25, 1.0, 0.0, 5.0, 1.0, 3.0, 310.0, "", "cooking,staple,canned", 68),
        ("Black Beans Canned", "Goya", "Pantry & Dry Goods", "Seasoned black beans", 1.29, "15oz", 114, 7.6, 0.5, 20.0, 7.5, 0.6, 461.0, "", "high-fiber,high-protein,vegan", 78),
        ("Creamy Peanut Butter", "Jif", "Pantry & Dry Goods", "Creamy peanut butter", 3.99, "16oz", 190, 7.0, 16.0, 8.0, 2.0, 3.0, 140.0, "peanuts", "high-protein,spread", 58),
        ("Pure Honey", "Nature Nate's", "Pantry & Dry Goods", "100% pure raw and unfiltered honey", 6.99, "12oz", 60, 0.0, 0.0, 17.0, 0.0, 17.0, 0.0, "", "natural,sweetener", 40),
        ("All-Purpose Flour", "King Arthur", "Pantry & Dry Goods", "Unbleached all-purpose flour", 3.49, "5lb", 120, 4.0, 0.0, 25.0, 1.0, 0.0, 0.0, "gluten", "baking,staple", 50),
        ("Chicken Broth", "Swanson", "Pantry & Dry Goods", "100% natural chicken broth", 2.49, "32oz", 10, 1.0, 0.5, 1.0, 0.0, 1.0, 860.0, "", "cooking,soup,low-calorie", 55),
        ("Soy Sauce", "Kikkoman", "Pantry & Dry Goods", "Naturally brewed soy sauce", 3.29, "10oz", 10, 1.0, 0.0, 1.0, 0.0, 0.0, 920.0, "soy,gluten", "asian,condiment", 50),
        # Frozen Foods
        ("Pepperoni Frozen Pizza", "DiGiorno", "Frozen Foods", "Rising crust pepperoni pizza", 5.99, "each", 310, 13.0, 14.0, 34.0, 2.0, 7.0, 760.0, "gluten,dairy", "quick-meal,indulgent", 22),
        ("Frozen Mixed Vegetables", "Birds Eye", "Frozen Foods", "Steam-in-bag mixed vegetables", 2.49, "16oz", 65, 3.0, 0.5, 12.0, 4.0, 4.0, 40.0, "", "healthy,quick,vegan", 82),
        ("Vanilla Ice Cream", "Häagen-Dazs", "Frozen Foods", "Vanilla bean ice cream pint", 4.99, "pint", 270, 5.0, 17.0, 23.0, 0.0, 21.0, 70.0, "dairy,eggs", "dessert,indulgent", 18),
        ("Frozen Blueberries", "Wyman's", "Frozen Foods", "Wild blueberries flash-frozen", 3.99, "12oz", 70, 0.5, 0.0, 17.0, 3.0, 11.0, 0.0, "", "antioxidant,smoothie,fruit", 85),
        ("Chicken Nuggets", "Tyson", "Frozen Foods", "Crispy chicken nuggets family pack", 6.49, "2lb", 270, 13.0, 17.0, 16.0, 1.0, 0.0, 540.0, "gluten", "kids,quick-meal", 28),
        ("Frozen Chopped Spinach", "Green Giant", "Frozen Foods", "Chopped spinach portions", 1.99, "10oz", 30, 3.0, 0.0, 3.0, 3.0, 0.0, 65.0, "", "healthy,vegan,low-calorie", 88),
        ("Fish Sticks", "Gorton's", "Frozen Foods", "Crunchy breaded fish sticks 20-pack", 4.99, "pack", 210, 9.0, 11.0, 20.0, 0.0, 2.0, 430.0, "gluten,fish", "kids,quick-meal", 32),
        ("Frozen Mango Chunks", "Dole", "Frozen Foods", "Flash-frozen mango chunks", 3.49, "16oz", 100, 0.8, 0.6, 25.0, 2.6, 23.0, 2.0, "", "smoothie,fruit,tropical", 65),
        ("Ice Cream Sandwiches", "Klondike", "Frozen Foods", "Classic vanilla ice cream sandwiches 6-pack", 4.99, "6-pack", 230, 3.0, 9.0, 33.0, 1.0, 20.0, 135.0, "dairy,gluten", "dessert,kids", 15),
        ("Frozen Edamame", "Seapoint Farms", "Frozen Foods", "Shelled edamame soybeans", 2.99, "12oz", 120, 11.0, 5.0, 9.0, 4.0, 2.0, 6.0, "soy", "high-protein,vegan,healthy", 85),
        # Beverages
        ("Orange Juice", "Tropicana", "Beverages", "100% pure squeezed orange juice no pulp", 4.49, "52oz", 110, 2.0, 0.0, 26.0, 0.0, 22.0, 0.0, "", "breakfast,vitamin-c", 50),
        ("Whole Bean Coffee", "Starbucks", "Beverages", "Pike Place medium roast whole bean", 9.99, "12oz", 2, 0.3, 0.0, 0.0, 0.0, 0.0, 5.0, "", "premium,morning", 55),
        ("Green Tea Bags", "Bigelow", "Beverages", "Classic green tea 20-bag box", 3.99, "20-pack", 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "", "antioxidant,low-calorie,healthy", 90),
        ("Sparkling Water 12pk", "LaCroix", "Beverages", "Naturally flavored sparkling water variety pack", 5.99, "12-pack", 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "", "zero-calorie,hydration", 88),
        ("Cola 2-Liter", "Coca-Cola", "Beverages", "Classic Coca-Cola 2-liter bottle", 2.29, "each", 140, 0.0, 0.0, 39.0, 0.0, 39.0, 45.0, "", "soda", 10),
        ("Apple Juice", "Mott's", "Beverages", "100% apple juice from concentrate", 3.49, "64oz", 120, 0.0, 0.0, 29.0, 0.0, 24.0, 10.0, "", "kids,breakfast", 38),
        ("Coconut Water", "Vita Coco", "Beverages", "Pure coconut water", 2.99, "11oz", 45, 0.0, 0.0, 11.0, 0.0, 11.0, 25.0, "", "hydration,electrolytes,natural", 75),
        ("Fresh Lemonade", "Simply", "Beverages", "All-natural fresh lemonade", 3.99, "52oz", 120, 0.0, 0.0, 31.0, 0.0, 28.0, 15.0, "", "refreshing,natural", 30),
        ("Ginger Kombucha", "GT's", "Beverages", "Organic ginger kombucha", 3.49, "16oz", 50, 0.0, 0.0, 12.0, 0.0, 10.0, 10.0, "", "probiotic,organic,healthy", 78),
        # Snacks & Confectionery (last item Fruit Snacks will be out of stock)
        ("Tortilla Chips", "Tostitos", "Snacks & Confectionery", "Scoops tortilla chips", 3.99, "13oz", 140, 2.0, 7.0, 19.0, 1.0, 0.0, 115.0, "", "party,snack", 35),
        ("Roasted Mixed Nuts", "Planters", "Snacks & Confectionery", "Deluxe mixed nuts lightly salted", 7.99, "16oz", 170, 5.0, 15.0, 6.0, 2.0, 1.0, 95.0, "nuts", "high-protein,heart-healthy", 68),
        ("Dark Chocolate Bar 72%", "Lindt", "Snacks & Confectionery", "Excellence 72% cocoa dark chocolate", 3.49, "3.5oz", 170, 2.0, 13.0, 15.0, 3.0, 7.0, 5.0, "dairy,soy", "antioxidant,indulgent", 55),
        ("Pretzel Twists", "Snyder's", "Snacks & Confectionery", "Classic pretzel twists", 3.29, "16oz", 110, 3.0, 0.0, 25.0, 1.0, 0.0, 450.0, "gluten", "low-fat,snack", 45),
        ("Oat Granola Bars", "Nature Valley", "Snacks & Confectionery", "Crunchy oat and honey granola bars 6-pack", 4.49, "6-pack", 190, 3.0, 7.0, 29.0, 2.0, 11.0, 180.0, "gluten", "on-the-go,breakfast", 42),
        ("Microwave Popcorn", "Orville Redenbacher", "Snacks & Confectionery", "Butter microwave popcorn 3-pack", 3.99, "3-pack", 170, 2.0, 12.0, 16.0, 3.0, 0.0, 300.0, "", "movie-night,whole-grain", 40),
        ("Classic Trail Mix", "Kirkland", "Snacks & Confectionery", "Nuts, raisins, and chocolate chips trail mix", 5.99, "16oz", 150, 4.0, 9.0, 14.0, 2.0, 9.0, 30.0, "nuts,dairy", "hiking,energy,snack", 52),
        ("Rice Cakes", "Quaker", "Snacks & Confectionery", "Lightly salted rice cakes", 3.29, "pack", 35, 1.0, 0.0, 7.0, 0.0, 0.0, 29.0, "", "gluten-free,low-calorie,diet", 65),
        ("Fruit Snacks", "Welch's", "Snacks & Confectionery", "Mixed fruit snacks 10-pouch box", 3.99, "10-pack", 80, 0.0, 0.0, 19.0, 0.0, 11.0, 15.0, "", "kids,on-the-go", 30),
        ("Sea Salt Pita Chips", "Stacy's", "Snacks & Confectionery", "Twice-baked sea salt pita chips", 3.79, "7oz", 130, 3.0, 5.0, 19.0, 1.0, 0.0, 270.0, "gluten", "snack,party", 48),
    ]

    # Mark some products as out-of-stock
    out_of_stock_names = {"Frozen Shrimp", "French Baguette", "Coconut Water", "Fruit Snacks", "Bone-in Ribeye"}

    products = {}
    for row in products_raw:
        name, brand, cat_name, desc, price, unit, cal, protein, fat, carbs, fiber, sugar, sodium, allergens, tags, health = row
        p = Product(
            name=name,
            brand=brand,
            category_id=categories[cat_name].id,
            description=desc,
            price=price,
            unit=unit,
            calories_per_serving=cal,
            protein_g=protein,
            fat_g=fat,
            carbs_g=carbs,
            fiber_g=fiber,
            sugar_g=sugar,
            sodium_mg=sodium,
            allergens=allergens,
            tags=tags,
            health_score=float(health),
            in_stock=name not in out_of_stock_names,
            popularity_score=float(rng.integers(40, 100)),
            image_url=f"https://placehold.co/200x200?text={name.replace(' ', '+')}",
        )
        session.add(p)
        session.flush()
        products[name] = p

    # --- Reviews ---
    _seed_reviews(session, products, rng)

    # --- Recipes ---
    _seed_recipes(session, products)

    # --- Demo user preference & purchase history ---
    _seed_demo_user(session, products, rng)

    session.commit()


def _seed_reviews(session: Session, products: dict, rng):
    reviewer_names = [
        "Sarah M.", "David K.", "Jennifer L.", "Mike T.", "Amy R.",
        "Chris P.", "Laura S.", "James W.", "Emily H.", "Robert N.",
        "Lisa G.", "John D.", "Maria C.", "Tom B.", "Rachel F.",
    ]

    reviews_data = {
        "Organic Bananas": [
            (5, "Perfect every time", "Always ripe and sweet. Great for smoothies and baking.", "consistent quality|good price", "sometimes bruised"),
            (4, "Good organic option", "Nice flavor but occasionally get green ones.", "organic|tasty", "ripeness varies"),
            (5, "Family favorite", "My kids love these. We go through a bunch every week.", "kid-friendly|affordable", ""),
        ],
        "Baby Spinach": [
            (5, "So fresh", "Stays fresh for days in the fridge. No wilting.", "long shelf life|pre-washed", ""),
            (4, "Great for salads", "Perfect portion size for two people.", "convenient|healthy", "price is a bit high"),
        ],
        "Greek Yogurt": [
            (5, "Best protein source", "Thick, creamy, and packed with protein. My go-to breakfast.", "high protein|creamy texture", ""),
            (4, "Great plain yogurt", "Good base for adding fruit and granola.", "versatile|healthy", "container could be bigger"),
            (5, "Meal prep essential", "I use this for everything - smoothies, dressings, desserts.", "versatile|great value", ""),
        ],
        "Chicken Breast": [
            (4, "Reliable quality", "Consistent size and quality. Good for meal prep.", "consistent|good for cooking", "can be dry if overcooked"),
            (5, "Lean and fresh", "Always fresh, no weird textures. Great price per pound.", "fresh|affordable", ""),
            (3, "Average", "It's chicken breast. Does the job but nothing special.", "affordable", "bland on its own|packaging could be better"),
        ],
        "Atlantic Salmon Fillet": [
            (5, "Restaurant quality", "Beautiful color, great flavor. Cooks perfectly every time.", "fresh|great flavor|omega-3", "pricey"),
            (4, "Good fish", "Solid quality for the price. Nice for a weeknight dinner.", "good quality|easy to cook", "skin can be tough"),
        ],
        "Sourdough Bread": [
            (5, "Amazing crust", "Perfect sourdough tang with a crusty exterior and soft inside.", "great flavor|perfect texture|fresh", ""),
            (4, "Good artisan bread", "Nice sour flavor. Goes stale after 2 days though.", "authentic taste|good crust", "short shelf life"),
            (5, "Best bread in store", "I drive across town just for this bread. That good.", "exceptional quality|artisan", "sells out fast"),
        ],
        "Extra Virgin Olive Oil": [
            (5, "Kitchen staple", "Great flavor for both cooking and dressings. Smooth taste.", "versatile|good flavor|quality", ""),
            (4, "Solid olive oil", "Good everyday olive oil at a reasonable price.", "good value|all-purpose", "bottle could pour better"),
        ],
        "Spaghetti Pasta": [
            (5, "Perfect al dente", "Cooks perfectly every time. Great texture.", "consistent|affordable|good texture", ""),
            (4, "Reliable pasta", "Our go-to pasta brand. Never disappoints.", "reliable|good price", "box could be resealable"),
        ],
        "Frozen Mixed Vegetables": [
            (4, "Convenient healthy side", "Steam-in-bag makes weeknight dinners easy.", "convenient|healthy|quick", "texture can be mushy"),
            (3, "Decent frozen veggies", "OK for what they are. Nothing special.", "affordable|convenient", "not as good as fresh|limited variety"),
        ],
        "Whole Milk": [
            (5, "Fresh and creamy", "Best whole milk we've tried. Rich and creamy.", "fresh taste|creamy|great for baking", ""),
            (4, "Good everyday milk", "Reliable quality, good price per gallon.", "good value|consistent", "heavy gallon jug"),
        ],
        "Pepperoni Frozen Pizza": [
            (3, "It's fine", "Decent for a frozen pizza. Crust is the best part.", "good crust|quick meal", "too much grease|not enough pepperoni"),
            (4, "Better than most frozen", "Rising crust is actually good. Better than delivery on a lazy night.", "good crust|convenient", "high sodium"),
        ],
        "Vanilla Ice Cream": [
            (5, "Pure luxury", "Rich, creamy, real vanilla bean specks. Worth every penny.", "rich flavor|real vanilla|creamy", "expensive"),
            (5, "Best ice cream ever", "Nothing compares. Smooth, dense, and perfectly sweet.", "premium quality|amazing texture", "small container for the price"),
        ],
        "Whole Bean Coffee": [
            (4, "Good daily brew", "Solid medium roast. Not too acidic.", "smooth flavor|well-balanced", "could be fresher"),
            (5, "My morning ritual", "Perfect roast level, great aroma. Worth the price.", "great aroma|consistent roast|smooth", ""),
        ],
        "Creamy Peanut Butter": [
            (5, "Classic favorite", "Creamy, spreadable, great taste. A pantry must-have.", "great taste|smooth texture|affordable", ""),
            (4, "Reliable PB", "Goes great on toast and in sandwiches.", "good flavor|versatile", "oil separation"),
        ],
        "Dark Chocolate Bar 72%": [
            (5, "Chocolate perfection", "Perfect balance of bitter and sweet. Smooth melt.", "great flavor|smooth texture|quality cocoa", ""),
            (4, "Nice dark chocolate", "Good quality for the price. Nice snap when you break it.", "good value|satisfying", "could be darker"),
        ],
        "Avocados": [
            (4, "Usually good", "Creamy and delicious when ripe. Buy a few days ahead.", "creamy|versatile", "ripeness is hit or miss"),
            (3, "Hit or miss", "Sometimes perfect, sometimes rock hard or overripe.", "good when ripe|healthy fats", "inconsistent ripeness|expensive per unit"),
        ],
        "Large Eggs Dozen": [
            (5, "Great eggs", "Bright orange yolks, strong shells. Cage-free quality shows.", "fresh|cage-free|great yolks", ""),
            (4, "Solid choice", "Good consistent quality. Nice for everyday cooking.", "reliable|good value", "occasional double yolk (not a complaint!)"),
        ],
        "Roasted Mixed Nuts": [
            (5, "Perfect snack", "Great variety and lightly salted. Perfect for snacking.", "great variety|lightly salted|fresh", ""),
            (4, "Good quality nuts", "Nice mix, though I wish there were more cashews.", "quality nuts|good value", "too many peanuts"),
        ],
        "Basmati Rice": [
            (5, "Fluffy perfection", "Long grains, fluffy texture, amazing aroma. Best rice I've bought.", "aromatic|fluffy|long grains", ""),
            (4, "Great rice", "Cooks well and has a nice nutty flavor.", "good flavor|consistent", "takes longer to cook than regular rice"),
        ],
        "Black Beans Canned": [
            (4, "Versatile staple", "Great for tacos, salads, and soups. Good seasoning.", "versatile|well-seasoned|affordable", "high sodium"),
            (5, "Best canned beans", "Firm texture, great flavor. I always stock up.", "great texture|flavorful|good price", ""),
        ],
        "Sparkling Water 12pk": [
            (5, "Refreshing", "So much better than soda. Variety pack is great.", "zero calorie|refreshing|great variety", ""),
            (4, "Good flavored water", "Nice fizz, subtle flavors. My daily drink.", "light flavor|good fizz", "some flavors are weak"),
        ],
        "Green Tea Bags": [
            (4, "Nice afternoon tea", "Smooth taste, not bitter. Good for daily drinking.", "smooth|not bitter|affordable", "string could be longer"),
            (5, "Health in a cup", "Great flavor and the antioxidant benefits are a bonus.", "healthy|great flavor|easy to brew", ""),
        ],
        "Oat Granola Bars": [
            (3, "OK snack", "Crunchy but crumbly. Gets everywhere.", "crunchy|decent flavor", "very crumbly|too sweet"),
            (4, "Good on-the-go", "Handy for hiking and work snacks.", "portable|filling", "crumbly"),
        ],
        "Almond Milk": [
            (5, "Best dairy alternative", "Smooth, creamy, great in coffee. No weird aftertaste.", "smooth|great in coffee|low calorie", ""),
            (4, "Good milk substitute", "Works well in cereal and smoothies.", "versatile|dairy-free", "thin compared to real milk"),
        ],
        "Frozen Blueberries": [
            (5, "Smoothie essential", "Perfect for smoothies and overnight oats. Great value.", "great for smoothies|convenient|wild blueberries", ""),
            (4, "Nice frozen fruit", "Good quality, individually frozen so they don't clump.", "IQF quality|versatile", "stains everything purple"),
        ],
        "Sweet Potatoes": [
            (4, "Great roasted", "Sweet and delicious when roasted. Healthy side dish.", "nutritious|versatile|sweet flavor", "can take a while to cook"),
            (5, "Superfood staple", "Love these baked with a little butter. So good.", "healthy|filling|affordable", ""),
        ],
        "Ground Turkey": [
            (4, "Lean alternative", "Good lean option for tacos and pasta sauce.", "lean|versatile|healthy", "less flavorful than beef"),
            (3, "OK substitute", "It works but you need to season it well.", "low fat|affordable", "dry if overcooked|bland"),
        ],
        "Chicken Broth": [
            (5, "Flavor base", "Rich flavor, perfect for soups and risotto.", "great flavor|versatile|natural", ""),
            (4, "Good stock", "Solid chicken flavor. Good for everyday cooking.", "convenient|good flavor", "high sodium"),
        ],
    }

    review_idx = 0
    for product_name, revs in reviews_data.items():
        if product_name not in products:
            continue
        product = products[product_name]
        for rating, title, body, pros, cons in revs:
            reviewer = reviewer_names[review_idx % len(reviewer_names)]
            days_ago = int(rng.integers(1, 90))
            review = Review(
                product_id=product.id,
                reviewer_name=reviewer,
                rating=rating,
                title=title,
                body=body,
                pros=pros,
                cons=cons,
                verified_purchase=bool(rng.random() > 0.15),
                created_at=f"2026-{max(1, 4 - days_ago // 30):02d}-{max(1, days_ago % 28):02d}",
            )
            session.add(review)
            review_idx += 1


def _seed_recipes(session: Session, products: dict):
    recipes = [
        {
            "name": "Classic Spaghetti Bolognese",
            "description": "Rich and hearty Italian meat sauce over spaghetti pasta",
            "cuisine": "Italian",
            "difficulty": "easy",
            "prep_time_min": 10,
            "cook_time_min": 25,
            "servings": 4,
            "tags": "comfort-food,dinner,family",
            "instructions": "Bring a large pot of salted water to boil for pasta.\nBrown ground beef in a large skillet over medium-high heat, breaking into small pieces.\nAdd diced tomatoes, salt, pepper, and Italian seasoning. Simmer for 15 minutes.\nCook spaghetti according to package directions. Drain.\nServe sauce over pasta with grated cheese on top.",
            "ingredients": [
                ("Spaghetti Pasta", 1.0, "lb"),
                ("Ground Beef 80/20", 1.0, "lb"),
                ("Canned Diced Tomatoes", 2.0, "cans"),
                ("Extra Virgin Olive Oil", 2.0, "tbsp"),
                (None, 3.0, "cloves", "Garlic"),
                (None, 1.0, "medium", "Onion"),
            ],
        },
        {
            "name": "Chicken Stir-Fry",
            "description": "Quick and colorful chicken stir-fry with crisp vegetables",
            "cuisine": "Asian",
            "difficulty": "easy",
            "prep_time_min": 10,
            "cook_time_min": 10,
            "servings": 4,
            "tags": "quick,healthy,dinner",
            "instructions": "Cut chicken breast into thin strips and season with soy sauce.\nHeat olive oil in a wok or large skillet over high heat.\nCook chicken strips for 3-4 minutes until golden. Remove and set aside.\nAdd broccoli and bell peppers. Stir-fry for 3 minutes.\nReturn chicken, add remaining soy sauce, toss to combine.\nServe over cooked basmati rice.",
            "ingredients": [
                ("Chicken Breast", 1.5, "lb"),
                ("Broccoli Crowns", 1.0, "lb"),
                ("Mixed Bell Peppers", 1.0, "pack"),
                ("Soy Sauce", 3.0, "tbsp"),
                ("Basmati Rice", 2.0, "cups"),
                ("Extra Virgin Olive Oil", 2.0, "tbsp"),
            ],
        },
        {
            "name": "Grilled Salmon with Vegetables",
            "description": "Heart-healthy salmon with roasted sweet potatoes and broccoli",
            "cuisine": "American",
            "difficulty": "medium",
            "prep_time_min": 10,
            "cook_time_min": 20,
            "servings": 2,
            "tags": "healthy,omega-3,dinner",
            "instructions": "Preheat oven to 425F.\nCube sweet potatoes and toss with olive oil, salt, pepper. Roast for 15 minutes.\nAdd broccoli florets to the pan. Roast another 10 minutes.\nSeason salmon with lemon juice, salt, and pepper.\nPan-sear salmon skin-side down for 4 minutes, flip and cook 3 more minutes.\nServe salmon over roasted vegetables with lemon wedges.",
            "ingredients": [
                ("Atlantic Salmon Fillet", 0.75, "lb"),
                ("Sweet Potatoes", 1.0, "lb"),
                ("Broccoli Crowns", 0.5, "lb"),
                ("Extra Virgin Olive Oil", 2.0, "tbsp"),
                ("Lemons", 1.0, "each"),
            ],
        },
        {
            "name": "Black Bean Tacos",
            "description": "Quick vegetarian tacos with seasoned black beans and fresh toppings",
            "cuisine": "Mexican",
            "difficulty": "easy",
            "prep_time_min": 5,
            "cook_time_min": 10,
            "servings": 4,
            "tags": "vegetarian,quick,budget-friendly",
            "instructions": "Heat black beans in a saucepan with cumin, chili powder, and garlic powder.\nWarm tortillas in a dry skillet or microwave.\nDice avocados and tomatoes for topping.\nAssemble tacos: beans, diced avocado, tomatoes, shredded cheese.\nSqueeze lime juice over tacos and serve.",
            "ingredients": [
                ("Black Beans Canned", 2.0, "cans"),
                ("Whole Wheat Tortillas", 1.0, "pack"),
                ("Avocados", 2.0, "each"),
                ("Roma Tomatoes", 2.0, "each"),
                ("Shredded Mozzarella", 0.5, "cup"),
                ("Lemons", 1.0, "each"),
            ],
        },
        {
            "name": "Homemade Pizza Margherita",
            "description": "Classic Italian margherita pizza with fresh mozzarella and tomato sauce",
            "cuisine": "Italian",
            "difficulty": "medium",
            "prep_time_min": 30,
            "cook_time_min": 15,
            "servings": 4,
            "tags": "italian,family,weekend",
            "instructions": "Mix flour, yeast, water, salt, and olive oil. Knead for 8 minutes.\nLet dough rise for 1 hour in a warm place.\nPreheat oven to 475F with a baking sheet inside.\nRoll out dough on a floured surface.\nSpread crushed tomatoes over dough, leaving a border.\nTop with torn mozzarella and drizzle with olive oil.\nBake for 12-15 minutes until crust is golden and cheese is bubbly.",
            "ingredients": [
                ("All-Purpose Flour", 3.0, "cups"),
                ("Canned Diced Tomatoes", 1.0, "can"),
                ("Shredded Mozzarella", 1.0, "cup"),
                ("Extra Virgin Olive Oil", 3.0, "tbsp"),
                (None, 1.0, "packet", "Active dry yeast"),
                (None, 4.0, "leaves", "Fresh basil"),
            ],
        },
        {
            "name": "Greek Salad",
            "description": "Fresh Mediterranean salad with crisp vegetables and tangy dressing",
            "cuisine": "Mediterranean",
            "difficulty": "easy",
            "prep_time_min": 10,
            "cook_time_min": 0,
            "servings": 4,
            "tags": "healthy,vegetarian,no-cook,quick",
            "instructions": "Chop tomatoes into wedges.\nSlice cucumber and red onion thinly.\nCombine vegetables in a large bowl.\nDrizzle with olive oil and lemon juice.\nSeason with salt, pepper, and dried oregano.\nToss gently and serve immediately.",
            "ingredients": [
                ("Roma Tomatoes", 4.0, "each"),
                ("Extra Virgin Olive Oil", 3.0, "tbsp"),
                ("Lemons", 1.0, "each"),
                (None, 1.0, "large", "Cucumber"),
                (None, 0.5, "medium", "Red onion"),
                (None, 0.5, "cup", "Feta cheese"),
            ],
        },
        {
            "name": "Banana Smoothie Bowl",
            "description": "Thick and creamy smoothie bowl topped with granola and fresh berries",
            "cuisine": "Breakfast",
            "difficulty": "easy",
            "prep_time_min": 5,
            "cook_time_min": 0,
            "servings": 2,
            "tags": "breakfast,healthy,quick,no-cook",
            "instructions": "Blend frozen bananas and Greek yogurt until thick and smooth.\nPour into bowls.\nTop with fresh blueberries.\nDrizzle with honey.\nCrumble granola bars on top for crunch.\nServe immediately.",
            "ingredients": [
                ("Organic Bananas", 3.0, "each"),
                ("Greek Yogurt", 1.0, "cup"),
                ("Fresh Blueberries", 0.5, "cup"),
                ("Pure Honey", 2.0, "tbsp"),
                ("Oat Granola Bars", 2.0, "bars"),
            ],
        },
        {
            "name": "Pork Tenderloin with Sweet Potatoes",
            "description": "Juicy roasted pork tenderloin with caramelized sweet potatoes",
            "cuisine": "American",
            "difficulty": "medium",
            "prep_time_min": 10,
            "cook_time_min": 35,
            "servings": 4,
            "tags": "dinner,roast,comfort-food",
            "instructions": "Preheat oven to 400F.\nSeason pork tenderloin with salt, pepper, and herbs.\nSear pork in a hot oven-safe skillet with butter for 2 minutes per side.\nCube sweet potatoes and toss with olive oil and salt.\nArrange sweet potatoes around the pork in the skillet.\nAdd chicken broth to the pan.\nRoast for 25-30 minutes until pork reaches 145F internal.\nRest for 5 minutes before slicing.",
            "ingredients": [
                ("Pork Tenderloin", 1.5, "lb"),
                ("Sweet Potatoes", 1.5, "lb"),
                ("Extra Virgin Olive Oil", 2.0, "tbsp"),
                ("Unsalted Butter", 2.0, "tbsp"),
                ("Chicken Broth", 0.5, "cup"),
            ],
        },
        {
            "name": "Shrimp Scampi Pasta",
            "description": "Garlicky butter shrimp over linguine with lemon and white wine",
            "cuisine": "Italian",
            "difficulty": "medium",
            "prep_time_min": 10,
            "cook_time_min": 15,
            "servings": 4,
            "tags": "seafood,italian,dinner",
            "instructions": "Cook spaghetti according to package directions. Reserve 1 cup pasta water.\nMelt butter in a large skillet over medium heat.\nAdd garlic and cook for 30 seconds until fragrant.\nAdd shrimp and cook 2-3 minutes per side until pink.\nAdd lemon juice and a splash of pasta water.\nToss in cooked pasta and combine well.\nSeason with salt, pepper, and red pepper flakes.",
            "ingredients": [
                ("Frozen Shrimp", 1.0, "lb"),
                ("Spaghetti Pasta", 1.0, "lb"),
                ("Unsalted Butter", 4.0, "tbsp"),
                ("Lemons", 2.0, "each"),
                ("Extra Virgin Olive Oil", 2.0, "tbsp"),
                (None, 4.0, "cloves", "Garlic"),
            ],
        },
        {
            "name": "Chicken Caesar Salad",
            "description": "Classic Caesar salad with grilled chicken and crunchy croutons",
            "cuisine": "American",
            "difficulty": "easy",
            "prep_time_min": 10,
            "cook_time_min": 10,
            "servings": 2,
            "tags": "healthy,lunch,quick,high-protein",
            "instructions": "Season chicken breast with salt, pepper, and olive oil.\nGrill or pan-sear chicken for 5-6 minutes per side until cooked through.\nLet chicken rest 5 minutes, then slice.\nCube sourdough bread, toss with olive oil, and toast until golden.\nArrange spinach in bowls.\nTop with sliced chicken, croutons, and shaved cheese.\nDrizzle with lemon juice and olive oil dressing.",
            "ingredients": [
                ("Chicken Breast", 0.75, "lb"),
                ("Baby Spinach", 1.0, "bag"),
                ("Cheddar Cheese Block", 2.0, "oz"),
                ("Sourdough Bread", 2.0, "slices"),
                ("Lemons", 1.0, "each"),
                ("Extra Virgin Olive Oil", 2.0, "tbsp"),
            ],
        },
        {
            "name": "Overnight Oats with Berries",
            "description": "No-cook creamy overnight oats with blueberries and honey",
            "cuisine": "Breakfast",
            "difficulty": "easy",
            "prep_time_min": 5,
            "cook_time_min": 0,
            "servings": 2,
            "tags": "breakfast,meal-prep,healthy,no-cook",
            "instructions": "Combine oats, almond milk, and yogurt in two jars.\nStir in honey.\nRefrigerate overnight (at least 6 hours).\nIn the morning, top with fresh or frozen blueberries.\nEnjoy cold or microwave for 1 minute if you prefer warm.",
            "ingredients": [
                ("Greek Yogurt", 0.5, "cup"),
                ("Fresh Blueberries", 0.5, "cup"),
                ("Pure Honey", 2.0, "tbsp"),
                ("Almond Milk", 1.0, "cup"),
                (None, 1.0, "cup", "Rolled oats"),
            ],
        },
        {
            "name": "Classic Beef Burgers",
            "description": "Juicy homemade beef burgers with all the fixings",
            "cuisine": "American",
            "difficulty": "easy",
            "prep_time_min": 10,
            "cook_time_min": 12,
            "servings": 4,
            "tags": "grilling,family,dinner,classic",
            "instructions": "Divide ground beef into 4 equal portions and shape into patties.\nSeason generously with salt and pepper.\nGrill or cook in a hot skillet for 4-5 minutes per side for medium.\nPlace cheese on patties during last minute of cooking to melt.\nToast hamburger buns on the grill.\nAssemble burgers with tomato slices, spinach, and your favorite condiments.",
            "ingredients": [
                ("Ground Beef 80/20", 1.5, "lb"),
                ("Hamburger Buns", 4.0, "buns"),
                ("Cheddar Cheese Block", 4.0, "slices"),
                ("Roma Tomatoes", 2.0, "each"),
                ("Baby Spinach", 1.0, "handful"),
            ],
        },
        {
            "name": "Thai Coconut Curry",
            "description": "Creamy coconut curry with chicken and colorful vegetables",
            "cuisine": "Asian",
            "difficulty": "medium",
            "prep_time_min": 15,
            "cook_time_min": 20,
            "servings": 4,
            "tags": "curry,spicy,dinner,comfort-food",
            "instructions": "Cut chicken into bite-sized pieces.\nHeat oil in a large pot over medium heat.\nCook chicken for 5 minutes until browned.\nAdd curry paste and cook for 1 minute.\nPour in coconut water and bring to a simmer.\nAdd sliced bell peppers and cook for 10 minutes.\nSeason with soy sauce and serve over basmati rice.",
            "ingredients": [
                ("Chicken Breast", 1.0, "lb"),
                ("Coconut Water", 2.0, "cans"),
                ("Basmati Rice", 2.0, "cups"),
                ("Mixed Bell Peppers", 1.0, "pack"),
                ("Soy Sauce", 2.0, "tbsp"),
                (None, 2.0, "tbsp", "Curry paste"),
            ],
        },
        {
            "name": "Avocado Toast with Eggs",
            "description": "Trendy avocado toast with perfectly cooked eggs and everything seasoning",
            "cuisine": "Breakfast",
            "difficulty": "easy",
            "prep_time_min": 5,
            "cook_time_min": 5,
            "servings": 2,
            "tags": "breakfast,quick,trendy,healthy",
            "instructions": "Toast sourdough bread slices until golden.\nMash avocados with lemon juice, salt, and pepper.\nFry or poach eggs to your preference.\nSpread mashed avocado on toast.\nTop each slice with an egg.\nGarnish with diced tomatoes and everything seasoning.",
            "ingredients": [
                ("Sourdough Bread", 4.0, "slices"),
                ("Avocados", 2.0, "each"),
                ("Large Eggs Dozen", 4.0, "eggs"),
                ("Lemons", 0.5, "each"),
                ("Roma Tomatoes", 1.0, "each"),
            ],
        },
        {
            "name": "Chocolate Peanut Butter Smoothie",
            "description": "Rich and creamy chocolate peanut butter protein smoothie",
            "cuisine": "Snack",
            "difficulty": "easy",
            "prep_time_min": 5,
            "cook_time_min": 0,
            "servings": 2,
            "tags": "smoothie,protein,snack,quick",
            "instructions": "Add bananas, peanut butter, almond milk, and broken chocolate pieces to a blender.\nAdd honey for sweetness.\nBlend on high for 60 seconds until smooth.\nPour into glasses.\nOptionally top with a drizzle of peanut butter and chocolate shavings.",
            "ingredients": [
                ("Organic Bananas", 2.0, "each"),
                ("Creamy Peanut Butter", 2.0, "tbsp"),
                ("Almond Milk", 1.5, "cups"),
                ("Dark Chocolate Bar 72%", 1.0, "oz"),
                ("Pure Honey", 1.0, "tbsp"),
            ],
        },
    ]

    for r_data in recipes:
        recipe = Recipe(
            name=r_data["name"],
            description=r_data["description"],
            cuisine=r_data["cuisine"],
            difficulty=r_data["difficulty"],
            prep_time_min=r_data["prep_time_min"],
            cook_time_min=r_data["cook_time_min"],
            servings=r_data["servings"],
            tags=r_data["tags"],
            instructions=r_data["instructions"],
            image_url=f"https://placehold.co/400x300?text={r_data['name'].replace(' ', '+')}",
        )
        session.add(recipe)
        session.flush()

        for ing in r_data["ingredients"]:
            if ing[0] is not None and ing[0] in products:
                ri = RecipeIngredient(
                    recipe_id=recipe.id,
                    product_id=products[ing[0]].id,
                    name=ing[0],
                    quantity=ing[1],
                    unit=ing[2],
                )
            else:
                ri = RecipeIngredient(
                    recipe_id=recipe.id,
                    product_id=None,
                    name=ing[3] if len(ing) > 3 else ing[0] or "Unknown",
                    quantity=ing[1],
                    unit=ing[2],
                )
            session.add(ri)


def _seed_demo_user(session: Session, products: dict, rng):
    demo_session = "demo-user-001"

    pref = UserPreference(
        session_id=demo_session,
        dietary_restrictions="",
        allergens="shellfish",
        budget_preference="moderate",
        favorite_cuisines="Italian,American",
        household_size=3,
    )
    session.add(pref)

    frequently_bought = [
        "Organic Bananas", "Whole Milk", "Large Eggs Dozen", "Chicken Breast",
        "Sourdough Bread", "Baby Spinach", "Greek Yogurt", "Spaghetti Pasta",
        "Extra Virgin Olive Oil", "Canned Diced Tomatoes", "Cheddar Cheese Block",
        "Roma Tomatoes", "Ground Beef 80/20", "Basmati Rice", "Unsalted Butter",
        "Broccoli Crowns", "Sweet Potatoes", "Black Beans Canned", "Lemons",
        "Creamy Peanut Butter",
    ]

    for i, product_name in enumerate(frequently_bought):
        if product_name not in products:
            continue
        product = products[product_name]
        days_ago = int(rng.integers(1, 30))
        qty = float(rng.choice([1, 1, 2, 2, 3]))
        ph = PurchaseHistory(
            session_id=demo_session,
            product_id=product.id,
            quantity=qty,
            purchased_at=f"2026-03-{max(1, 30 - days_ago):02d}",
            price_paid=product.price * qty,
        )
        session.add(ph)
