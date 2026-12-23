
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.user import User
from app.models.cart import Cart, CartItem
from app.models.dish import Dish
from app.schemas.cart import (
    AddToCartRequest,
    UpdateCartItemRequest,
    CartResponse,
)
from app.api.auth import get_current_user

router = APIRouter(
    prefix="/api/cart",
    tags=["Cart Management"]
)


def check_diet(user: User, dish: Dish) -> bool:
    diet = (user.diet or "").lower().strip()
    veg_type = (dish.veg_type or "").lower().strip()
    veg_type = veg_type.replace("-", "").replace("_", "").replace(" ", "")

    if diet == "veg":
        return veg_type in ["veg", "vegetarian"]

    if diet == "jain":
        return (
            veg_type in ["veg", "vegetarian"]
            and dish.jain_friendly is True
        )

    if diet == "eggetarian":
        return veg_type in [
            "veg", "vegetarian", "egg", "eggetarian", "eggitarian"
        ]

    if diet == "nonveg":
        return veg_type in [
            "veg", "vegetarian", "egg", "eggetarian",
            "eggitarian", "nonveg", "nonvegetarian"
        ]

    return False



def normalize_allergen(value: str) -> str:
    value = str(value).strip().lower()

    # Normalize common singular/plural differences.
    if value.endswith("ies"):
        value = value[:-3] + "y"
    elif value.endswith("s") and not value.endswith("ss"):
        value = value[:-1]

    return value


def check_allergens(user: User, dish: Dish) -> bool:
    user_allergens = {
        normalize_allergen(item)
        for item in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(item)
        for item in (dish.allergens or [])
    }

    return not bool(user_allergens.intersection(dish_allergens))

def get_user_cart(db: Session, user_id: int):
    return (
        db.query(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish)
        )
        .filter(Cart.user_id == user_id)
        .first()
    )


def build_cart_response(cart):
    if not cart:
        return {
            "cart_id": None,
            "restaurant_name": None,
            "items": [],
            "item_count": 0,
            "subtotal": 0,
        }

    items = []
    subtotal = 0
    item_count = 0
    restaurant_name = None

    for cart_item in cart.items:
        dish = cart_item.dish

        if not dish:
            continue

        line_total = dish.price * cart_item.quantity
        subtotal += line_total
        item_count += cart_item.quantity

        if dish.restaurant:
            restaurant_name = dish.restaurant.name

        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": dish.restaurant_id,
            "restaurant_name": (
                dish.restaurant.name if dish.restaurant else "Unknown"
            ),
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "total_price": line_total,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "allergens": dish.allergens or [],
        })

    return {
        "cart_id": cart.id,
        "restaurant_name": restaurant_name,
        "items": items,
        "item_count": item_count,
        "subtotal": subtotal,
    }


@router.get("/", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_user_cart(db, current_user.id)
    return build_cart_response(cart)


@router.post("/items", response_model=CartResponse)
def add_to_cart(
    data: AddToCartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dish = (
        db.query(Dish)
        .options(joinedload(Dish.restaurant))
        .filter(Dish.id == data.dish_id)
        .first()
    )

    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")

    if not check_diet(current_user, dish):
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your dietary preference",
        )

    if not check_allergens(current_user, dish):
        raise HTTPException(
            status_code=400,
            detail="This dish contains an allergen in your profile",
        )

    cart = get_user_cart(db, current_user.id)

    if not cart:
        cart = Cart(user_id=current_user.id)
        db.add(cart)
        db.flush()

    # Keep a single restaurant in each cart.
    for existing_item in cart.items:
        if existing_item.dish.restaurant_id != dish.restaurant_id:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Your cart already contains dishes from another "
                    "restaurant. Clear your cart before switching restaurants."
                ),
            )

    existing_item = next(
        (
            item for item in cart.items
            if item.dish_id == dish.id
        ),
        None,
    )

    if existing_item:
        new_quantity = existing_item.quantity + data.quantity

        if new_quantity > 20:
            raise HTTPException(
                status_code=400,
                detail="Maximum quantity per dish is 20",
            )

        existing_item.quantity = new_quantity
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=data.quantity,
            )
        )

    db.commit()

    cart = get_user_cart(db, current_user.id)
    return build_cart_response(cart)


@router.patch("/items/{dish_id}", response_model=CartResponse)
def update_cart_item(
    dish_id: str,
    data: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_user_cart(db, current_user.id)

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    item = next(
        (item for item in cart.items if item.dish_id == dish_id),
        None,
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart",
        )

    if not check_diet(current_user, item.dish):
        raise HTTPException(
            status_code=400,
            detail="This dish no longer matches your dietary preference",
        )

    if not check_allergens(current_user, item.dish):
        raise HTTPException(
            status_code=400,
            detail="This dish contains an allergen in your profile",
        )

    item.quantity = data.quantity
    db.commit()

    cart = get_user_cart(db, current_user.id)
    return build_cart_response(cart)


@router.delete("/items/{dish_id}", response_model=CartResponse)
def remove_cart_item(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_user_cart(db, current_user.id)

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    item = next(
        (item for item in cart.items if item.dish_id == dish_id),
        None,
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart",
        )

    db.delete(item)
    db.commit()

    cart = get_user_cart(db, current_user.id)
    return build_cart_response(cart)


@router.delete("/", response_model=CartResponse)
def clear_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_user_cart(db, current_user.id)

    if not cart:
        return build_cart_response(None)

    cart.items.clear()
    db.commit()

    cart = get_user_cart(db, current_user.id)
    return build_cart_response(cart)
