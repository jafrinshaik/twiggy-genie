
from datetime import datetime, timedelta
from uuid import uuid4

from pydantic import AnyHttpUrl
from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token

from app.mcp_server.auth import TwiggyTokenVerifier
from app.database.connection import SessionLocal
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderItem


# ============================================================
# MCP SERVER CONFIGURATION
# ============================================================

MCP_RESOURCE_URL = "http://127.0.0.1:8001/mcp"

mcp = MCPServer(
    name="Twiggy Genie",
    title="Twiggy Genie Food Ordering",
    instructions=(
        "You are connected to Twiggy Genie. "
        "Use the available restaurant and food-ordering tools. "
        "Always respect the authenticated user's dietary preferences "
        "and allergies. Never place an order without a valid preview "
        "and explicit customer confirmation."
    ),
    version="1.0.0",
    token_verifier=TwiggyTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("http://127.0.0.1:8000"),
        resource_server_url=AnyHttpUrl(MCP_RESOURCE_URL),
        required_scopes=[],
        validate_token_resource=False,
    ),
)


# ============================================================
# COMMON AUTHENTICATION AND VALIDATION HELPERS
# ============================================================

def get_authenticated_user(db):
    access_token = get_access_token()

    if not access_token or not access_token.subject:
        raise ValueError("Authentication required")

    try:
        user_id = int(access_token.subject)
    except (ValueError, TypeError):
        raise ValueError("Invalid authenticated user")

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise ValueError("User not found")

    return user


def normalize_value(value):
    return (
        str(value or "")
        .strip()
        .lower()
        .replace("-", " ")
        .replace("_", " ")
    )


def normalize_allergen(value):
    value = normalize_value(value)

    aliases = {
        "peanuts": "peanut",
        "groundnut": "peanut",
        "groundnuts": "peanut",
        "milk products": "milk",
        "dairy products": "milk",
        "tree nuts": "nuts",
        "almonds": "almond",
        "cashews": "cashew",
        "wheat flour": "wheat",
    }

    return aliases.get(value, value)


def check_diet(user, dish):
    """Check whether a dish is compatible with the user's diet."""

    diet = normalize_value(user.diet)
    veg_type = normalize_value(dish.veg_type)

    is_veg = veg_type in {"veg", "vegetarian"}
    is_egg = veg_type in {"egg", "eggetarian"}
    is_nonveg = veg_type in {
        "nonveg",
        "non veg",
        "non vegetarian",
        "meat",
    }

    if diet in {"veg", "vegetarian"}:
        return is_veg

    if diet == "jain":
        return is_veg and bool(dish.jain_friendly)

    if diet in {"eggetarian", "egg"}:
        return is_veg or is_egg

    if diet in {"nonveg", "non veg", "non vegetarian"}:
        return is_veg or is_egg or is_nonveg

    return False


def check_allergens(user, dish):
    """Return False if a dish contains a user's listed allergen."""

    user_allergens = {
        normalize_allergen(item)
        for item in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(item)
        for item in (dish.allergens or [])
    }

    return not bool(user_allergens.intersection(dish_allergens))


def check_dish_safety(user, dish):
    return (
        check_diet(user, dish)
        and check_allergens(user, dish)
    )


def get_user_cart(db, user):
    cart = db.query(Cart).filter(
        Cart.user_id == user.id
    ).first()

    if not cart:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()

    return cart


def get_restaurant_for_cart(db, cart):
    if not cart.items:
        return None

    first_dish = db.query(Dish).filter(
        Dish.id == cart.items[0].dish_id
    ).first()

    if not first_dish:
        return None

    return db.query(Restaurant).filter(
        Restaurant.id == first_dish.restaurant_id
    ).first()


def build_cart_response(db, cart):
    items = []
    subtotal = 0
    restaurant = get_restaurant_for_cart(db, cart)

    for cart_item in cart.items:
        dish = db.query(Dish).filter(
            Dish.id == cart_item.dish_id
        ).first()

        if not dish:
            continue

        item_total = dish.price * cart_item.quantity
        subtotal += item_total

        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": dish.restaurant_id,
            "restaurant_name": (
                dish.restaurant.name
                if dish.restaurant else None
            ),
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "total_price": item_total,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "allergens": dish.allergens or [],
        })

    return {
        "cart_id": cart.id,
        "restaurant_name": (
            restaurant.name if restaurant else None
        ),
        "items": items,
        "item_count": sum(
            item["quantity"] for item in items
        ),
        "subtotal": subtotal,
    }


def build_order_response(db, order):
    items = []

    for order_item in order.items:
        items.append({
            "dish_id": order_item.dish_id,
            "dish_name": order_item.dish_name,
            "quantity": order_item.quantity,
            "unit_price": order_item.unit_price,
            "total_price": (
                order_item.quantity * order_item.unit_price
            ),
        })

    restaurant_name = "Unknown restaurant"

    if order.items:
        dish = db.query(Dish).filter(
            Dish.id == order.items[0].dish_id
        ).first()

        if dish and dish.restaurant:
            restaurant_name = dish.restaurant.name

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_name": restaurant_name,
        "items": items,
        "item_count": sum(
            item["quantity"] for item in items
        ),
        "total_amount": order.total_amount,
        "created_at": (
            order.created_at.isoformat()
            if order.created_at else None
        ),
    }


# ============================================================
# TOOL 1: SEARCH RESTAURANTS
# ============================================================

@mcp.tool()
def search_restaurants(
    city: str = "",
    cuisine: str = "",
    veg_only: bool = False,
    max_price: int = 0,
    min_rating: float = 0,
    open_only: bool = True,
    limit: int = 10,
) -> dict:
    """
    Search restaurants using city, cuisine, price and rating.
    Automatically respects the authenticated user's diet
    and allergen restrictions.
    """

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        search_city = city.strip() or user.city or ""

        restaurants = db.query(Restaurant).all()
        results = []

        for restaurant in restaurants:

            if search_city and (
                restaurant.city or ""
            ).strip().lower() != search_city.lower():
                continue

            if cuisine and cuisine.lower() not in (
                restaurant.cuisine or ""
            ).lower():
                continue

            if open_only and not restaurant.is_open:
                continue

            if (restaurant.rating or 0) < min_rating:
                continue

            matching_dishes = []

            for dish in restaurant.dishes:

                if not check_dish_safety(user, dish):
                    continue

                if veg_only and normalize_value(
                    dish.veg_type
                ) not in {"veg", "vegetarian"}:
                    continue

                if max_price > 0 and dish.price > max_price:
                    continue

                matching_dishes.append(dish)

            if not matching_dishes:
                continue

            starting_price = min(
                dish.price for dish in matching_dishes
            )

            results.append({
                "restaurant_id": restaurant.id,
                "name": restaurant.name,
                "city": restaurant.city,
                "cuisine": restaurant.cuisine,
                "rating": restaurant.rating,
                "is_open": restaurant.is_open,
                "matching_dish_count": len(matching_dishes),
                "starting_price": starting_price,
            })

        results.sort(
            key=lambda item: (
                -(item["rating"] or 0),
                item["starting_price"]
            )
        )

        results = results[:max(1, min(limit, 20))]

        return {
            "success": True,
            "searched_city": search_city,
            "total_results": len(results),
            "restaurants": results,
        }

    finally:
        db.close()


# ============================================================
# TOOL 2: GET RESTAURANT MENU
# ============================================================

@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """
    Retrieve a restaurant menu.
    Only returns dishes compatible with the user's diet
    and allergen restrictions.
    """

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            return {
                "success": False,
                "message": "Restaurant not found."
            }

        safe_dishes = []

        for dish in restaurant.dishes:

            if not check_dish_safety(user, dish):
                continue

            safe_dishes.append({
                "dish_id": dish.id,
                "name": dish.name,
                "price": dish.price,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens or [],
                "rating": dish.rating,
                "prep_minutes": dish.prep_minutes,
            })

        return {
            "success": True,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "is_open": restaurant.is_open,
            "available_dishes": len(safe_dishes),
            "menu": safe_dishes,
        }

    finally:
        db.close()


# ============================================================
# TOOL 3: ADD DISH TO CART
# ============================================================

@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
) -> dict:
    """Add a dish to the authenticated user's cart."""

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        if quantity < 1 or quantity > 20:
            return {
                "success": False,
                "message": "Quantity must be between 1 and 20."
            }

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            return {
                "success": False,
                "message": "Dish not found."
            }

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            return {
                "success": False,
                "message": "Restaurant is unavailable or closed."
            }

        if not check_dish_safety(user, dish):
            return {
                "success": False,
                "message": (
                    "Dish violates your dietary or allergen restrictions."
                )
            }

        cart = get_user_cart(db, user)
        current_restaurant = get_restaurant_for_cart(db, cart)

        if (
            current_restaurant
            and current_restaurant.id != restaurant.id
        ):
            return {
                "success": False,
                "message": (
                    "Clear your cart before adding dishes "
                    "from another restaurant."
                )
            }

        existing_item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id
        ).first()

        current_quantity = (
            existing_item.quantity if existing_item else 0
        )

        new_quantity = current_quantity + quantity

        if new_quantity > 20:
            return {
                "success": False,
                "message": "Maximum quantity per dish is 20."
            }

        if existing_item:
            existing_item.quantity = new_quantity
        else:
            db.add(
                CartItem(
                    cart_id=cart.id,
                    dish_id=dish.id,
                    quantity=quantity
                )
            )

        db.commit()
        db.refresh(cart)

        response = build_cart_response(db, cart)

        return {
            "success": True,
            "message": f"{dish.name} added successfully.",
            "previous_quantity": current_quantity,
            "added_quantity": quantity,
            "final_quantity": new_quantity,
            "cart": response
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ============================================================
# TOOL 4: CLEAR CART
# ============================================================


@mcp.tool()
def clear_cart() -> dict:
    """
    Clear all items from the authenticated user's current cart.
    Does not cancel or delete existing orders.
    """

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        cart = get_user_cart(db, user)

        # Count items before deletion.
        removed_count = (
            db.query(CartItem)
            .filter(CartItem.cart_id == cart.id)
            .with_entities(CartItem.quantity)
            .all()
        )

        total_removed = sum(
            item.quantity for item in removed_count
        )

        # Delete cart items directly instead of clearing
        # the SQLAlchemy relationship collection.
        db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).delete(synchronize_session=False)

        db.commit()

        # Refresh the cart after deletion.
        db.expire(cart, ["items"])

        return {
            "success": True,
            "message": "Your cart has been cleared.",
            "removed_item_count": total_removed,
            "cart": {
                "cart_id": cart.id,
                "restaurant_name": None,
                "items": [],
                "item_count": 0,
                "subtotal": 0
            }
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

# ============================================================
# TOOL 5: VIEW CART
# ============================================================

@mcp.tool()
def view_cart() -> dict:
    """View the authenticated user's current cart."""

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        cart = get_user_cart(db, user)
        db.flush()

        response = build_cart_response(db, cart)

        return {
            "success": True,
            "cart": response,
        }

    finally:
        db.close()


# ============================================================
# TOOL 6: PREVIEW ORDER
# ============================================================

@mcp.tool()
def preview_order() -> dict:
    """
    Generate an order preview and temporary confirmation ID.
    The preview expires after 10 minutes.
    """

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)
        cart = get_user_cart(db, user)

        if not cart.items:
            return {
                "success": False,
                "message": "Your cart is empty."
            }

        restaurant = get_restaurant_for_cart(db, cart)

        if not restaurant:
            return {
                "success": False,
                "message": "Could not identify the restaurant."
            }

        if not restaurant.is_open:
            return {
                "success": False,
                "message": "Restaurant is currently closed."
            }

        order_items = []
        subtotal = 0

        for cart_item in cart.items:

            dish = db.query(Dish).filter(
                Dish.id == cart_item.dish_id
            ).first()

            if not dish:
                return {
                    "success": False,
                    "message": (
                        "A dish in your cart is no longer available."
                    )
                }

            if not check_dish_safety(user, dish):
                return {
                    "success": False,
                    "message": (
                        f"{dish.name} no longer satisfies your "
                        "dietary or allergen restrictions."
                    )
                }

            item_total = dish.price * cart_item.quantity
            subtotal += item_total

            order_items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": cart_item.quantity,
                "unit_price": dish.price,
                "total_price": item_total,
            })

        confirmation_id = str(uuid4())
        expiry = datetime.utcnow() + timedelta(minutes=10)

        order = Order(
            user_id=user.id,
            status="PENDING_CONFIRMATION",
            total_amount=subtotal,
            confirmation_id=confirmation_id,
            confirmation_expires_at=expiry,
        )

        db.add(order)
        db.flush()

        for item in order_items:
            db.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=item["dish_id"],
                    dish_name=item["dish_name"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                )
            )

        db.commit()

        return {
            "success": True,
            "confirmation_id": confirmation_id,
            "confirmation_expires_at": expiry.isoformat(),
            "restaurant_name": restaurant.name,
            "items": order_items,
            "item_count": sum(
                item["quantity"] for item in order_items
            ),
            "subtotal": subtotal,
            "requires_extra_confirmation": subtotal > 2000,
            "message": (
                "Please review your order and explicitly confirm "
                "before placing it."
            ),
        }

    finally:
        db.close()


# ============================================================
# TOOL 7: PLACE ORDER
# ============================================================

@mcp.tool()
def place_order(
    confirmation_id: str,
    high_value_confirmed: bool = False,
) -> dict:
    """
    Place an order using a valid, unexpired preview confirmation.
    Orders above ₹2,000 require additional customer confirmation.
    """

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        order = db.query(Order).filter(
            Order.confirmation_id == confirmation_id,
            Order.user_id == user.id,
        ).first()

        if not order:
            return {
                "success": False,
                "message": "Invalid order confirmation."
            }

        if order.status != "PENDING_CONFIRMATION":
            return {
                "success": False,
                "message": "This confirmation is no longer valid."
            }

        if (
            not order.confirmation_expires_at
            or datetime.utcnow() > order.confirmation_expires_at
        ):
            return {
                "success": False,
                "message": (
                    "Order confirmation has expired. Preview again."
                )
            }

        if order.total_amount > 2000 and not high_value_confirmed:
            return {
                "success": False,
                "requires_extra_confirmation": True,
                "message": (
                    "This order exceeds ₹2,000. "
                    "Ask the customer for explicit additional confirmation."
                )
            }

        cart = get_user_cart(db, user)

        if not cart.items:
            return {
                "success": False,
                "message": "Your cart is empty."
            }

        restaurant = get_restaurant_for_cart(db, cart)

        if not restaurant or not restaurant.is_open:
            return {
                "success": False,
                "message": "Restaurant is unavailable or closed."
            }

        cart_snapshot = {}

        for cart_item in cart.items:
            cart_snapshot[str(cart_item.dish_id)] = cart_item.quantity

        order_snapshot = {}

        for item in order.items:
            order_snapshot[str(item.dish_id)] = item.quantity

        if cart_snapshot != order_snapshot:
            return {
                "success": False,
                "message": (
                    "Your cart changed after the preview. "
                    "Please preview your order again."
                )
            }

        for item in order.items:

            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish or not check_dish_safety(user, dish):
                return {
                    "success": False,
                    "message": (
                        "An item is unavailable or violates your "
                        "dietary/allergen restrictions."
                    )
                }

            if dish.price != item.unit_price:
                return {
                    "success": False,
                    "message": (
                        "A dish price has changed. "
                        "Please preview your order again."
                    )
                }

        order.status = "PLACED"
        order.confirmation_id = None
        order.confirmation_expires_at = None

        cart.items.clear()

        db.commit()
        db.refresh(order)

        return {
            "success": True,
            "message": "Your order has been placed successfully!",
            "order": build_order_response(db, order),
        }

    finally:
        db.close()


# ============================================================
# TOOL 8: TRACK ORDER
# ============================================================

@mcp.tool()
def track_order(order_id: int) -> dict:
    """Track an order belonging to the authenticated user."""

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id,
        ).first()

        if not order:
            return {
                "success": False,
                "message": "Order not found."
            }

        return {
            "success": True,
            "message": "Order tracking information retrieved.",
            "order": build_order_response(db, order),
        }

    finally:
        db.close()


# ============================================================
# TOOL 9: CANCEL ORDER
# ============================================================

@mcp.tool()
def cancel_order(order_id: int) -> dict:
    """Cancel an order if it is still in PLACED status."""

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id,
        ).first()

        if not order:
            return {
                "success": False,
                "message": "Order not found."
            }

        if order.status != "PLACED":
            return {
                "success": False,
                "message": (
                    f"Order cannot be cancelled because its "
                    f"current status is {order.status}."
                )
            }

        order.status = "CANCELLED"

        db.commit()
        db.refresh(order)

        return {
            "success": True,
            "message": "Your order has been cancelled.",
            "order": build_order_response(db, order),
        }

    finally:
        db.close()


# ============================================================
# START MCP SERVER
# ============================================================

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
        streamable_http_path="/mcp",
    )
