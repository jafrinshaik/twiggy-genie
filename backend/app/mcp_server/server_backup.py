
from pydantic import AnyHttpUrl
from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token

from app.mcp_server.auth import TwiggyTokenVerifier
from app.database.connection import SessionLocal
from app.models.user import User
from app.models.restaurant import Restaurant


# MCP authentication configuration
MCP_RESOURCE_URL = "http://127.0.0.1:8001/mcp"

mcp = MCPServer(
    name="Twiggy Genie",
    title="Twiggy Genie Food Ordering",
    instructions=(
        "You are connected to Twiggy Genie. "
        "Use its restaurant and food-ordering tools. "
        "Respect the authenticated user's dietary preferences "
        "and allergies."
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


def get_authenticated_user(db):
    access_token = get_access_token()

    if not access_token or not access_token.subject:
        raise ValueError("Authentication required")

    try:
        user_id = int(access_token.subject)
    except (ValueError, TypeError):
        raise ValueError("Invalid authenticated user")

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise ValueError("User not found")

    return user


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
    Search restaurants using the authenticated user's city
    and optional cuisine, vegetarian, price and rating filters.

    max_price is the maximum price of at least one matching dish.
    """

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        # Use the user's profile city when no city is provided.
        search_city = city.strip() or user.city or ""

        restaurants = db.query(Restaurant).all()

        results = []

        allowed_veg_types = {
            "veg",
            "vegetarian",
        }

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

                if veg_only and (
                    (dish.veg_type or "").lower()
                    not in allowed_veg_types
                ):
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

        safe_limit = max(1, min(limit, 20))
        results = results[:safe_limit]

        return {
            "success": True,
            "searched_city": search_city,
            "total_results": len(results),
            "restaurants": results,
        }

    finally:
        db.close()


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
        streamable_http_path="/mcp",
    )
