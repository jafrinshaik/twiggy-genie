
import math
from datetime import datetime, timezone, timedelta

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.restaurant import Restaurant
from app.models.dish import Dish


# Approximate travel speed for delivery ETA calculation
AVERAGE_DELIVERY_SPEED_KMPH = 25

# Fallback distance when customer coordinates are unavailable
DEFAULT_DELIVERY_DISTANCE_KM = 5


def calculate_distance(lat1, lng1, lat2, lng2):
    """Calculate distance between two geographic coordinates."""

    if None in (lat1, lng1, lat2, lng2):
        return DEFAULT_DELIVERY_DISTANCE_KM

    earth_radius = 6371

    lat1, lng1, lat2, lng2 = map(
        math.radians,
        [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    return earth_radius * 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )


def calculate_delivery_eta(prep_minutes, distance_km):
    travel_minutes = math.ceil(
        (distance_km / AVERAGE_DELIVERY_SPEED_KMPH) * 60
    )

    return prep_minutes + travel_minutes



def is_restaurant_available(restaurant):
    """Check restaurant availability using its opening hours."""

    if not restaurant.is_open:
        return False

    if not restaurant.open_hours:
        return True

    try:
        IST = timezone(timedelta(hours=5, minutes=30))
        now = datetime.now(IST).time()

        opening, closing = restaurant.open_hours.split("-")

        open_time = datetime.strptime(
            opening.strip(), "%H:%M"
        ).time()

        close_time = datetime.strptime(
            closing.strip(), "%H:%M"
        ).time()

        if close_time < open_time:
            return now >= open_time or now < close_time

        return open_time <= now < close_time

    except (ValueError, TypeError):
        return True


def search_restaurants(
    db: Session,
    city=None,
    cuisine=None,
    veg_only=None,
    max_price=None,
    min_rating=None,
    max_eta=None,
    user_lat=None,
    user_lng=None
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(
            func.lower(Restaurant.city) == city.lower()
        )

    if cuisine:
        query = query.filter(
            func.lower(Restaurant.cuisine) == cuisine.lower()
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    restaurants = query.all()

    results = []

    for restaurant in restaurants:

        if not is_restaurant_available(restaurant):
            continue

        dish_query = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id
        )

        if veg_only is True:
            dish_query = dish_query.filter(
                Dish.veg_type == "veg"
            )

        if max_price is not None:
            dish_query = dish_query.filter(
                Dish.price <= max_price
            )

        eligible_dishes = dish_query.all()

        if not eligible_dishes:
            continue

        # Use the fastest eligible dish for the ETA estimate.
        fastest_dish = min(
            eligible_dishes,
            key=lambda dish: dish.prep_minutes or 0
        )

        distance = calculate_distance(
            user_lat,
            user_lng,
            restaurant.lat,
            restaurant.lng
        )

        eta = calculate_delivery_eta(
            fastest_dish.prep_minutes or 0,
            distance
        )

        if max_eta is not None and eta > max_eta:
            continue

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "description": restaurant.description,
            "rating": restaurant.rating,
            "is_open": True,
            "price_band": restaurant.price_band,
            "distance_km": round(distance, 2),
            "delivery_eta_minutes": eta,
            "eligible_dish_count": len(eligible_dishes)
        })

    return results


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    veg_only=None,
    max_price=None
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        return None

    dishes_query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    if veg_only is True:
        dishes_query = dishes_query.filter(
            Dish.veg_type == "veg"
        )

    if max_price is not None:
        dishes_query = dishes_query.filter(
            Dish.price <= max_price
        )

    dishes = dishes_query.order_by(Dish.price).all()

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": is_restaurant_available(restaurant)
        },
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens or [],
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating
            }
            for dish in dishes
        ]
    }
