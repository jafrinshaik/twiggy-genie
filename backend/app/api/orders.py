import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.user import User
from app.models.cart import Cart, CartItem
from app.models.dish import Dish
from app.models.order import Order, OrderItem
from app.models.restaurant import Restaurant
from app.schemas.order import PlaceOrderRequest, OrderResponse
from app.api.auth import get_current_user
from app.api.cart import check_diet, check_allergens
from app.schemas.order import (
    OrderPreviewResponse,
    OrderItemResponse,
    OrderResponse,
    OrderHistoryResponse,
)

from app.schemas.order import (
    OrderPreviewResponse,
    OrderItemResponse,
    PlaceOrderRequest,
    OrderResponse,
)

from app.schemas.order import (
    OrderPreviewResponse,
    OrderItemResponse,
)

router = APIRouter(
    prefix="/api/orders",
    tags=["Order Management"]
)

CONFIRMATION_MINUTES = 10
HIGH_VALUE_LIMIT = 2000


def get_user_cart(db: Session, user_id: int):
    return (
        db.query(Cart)
        .options(
            joinedload(Cart.items)
            .joinedload(CartItem.dish)
            .joinedload(Dish.restaurant)
        )
        .filter(Cart.user_id == user_id)
        .first()
    )
def build_order_response(db: Session, order: Order):
    restaurant_name = "Unknown restaurant"

    if order.items:
        dish = (
            db.query(Dish)
            .filter(Dish.id == order.items[0].dish_id)
            .first()
        )

        if dish and dish.restaurant:
            restaurant_name = dish.restaurant.name

    items = [
        {
            "dish_id": item.dish_id,
            "dish_name": item.dish_name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "total_price": item.quantity * item.unit_price,
        }
        for item in order.items
    ]

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_name": restaurant_name,
        "items": items,
        "item_count": sum(item.quantity for item in order.items),
        "total_amount": order.total_amount,
        "created_at": order.created_at,
    }

@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_user_cart(db, current_user.id)

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    items = []
    subtotal = 0
    item_count = 0
    restaurant = None

    for cart_item in cart.items:
        dish = cart_item.dish

        if not dish:
            raise HTTPException(
                status_code=400,
                detail="A dish in your cart is no longer available"
            )

        if not check_diet(current_user, dish):
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} violates your dietary preference"
            )

        if not check_allergens(current_user, dish):
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} contains an allergen in your profile"
            )

        if not dish.restaurant or not dish.restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="The restaurant is currently closed"
            )

        restaurant = dish.restaurant

        line_total = dish.price * cart_item.quantity
        subtotal += line_total
        item_count += cart_item.quantity

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "total_price": line_total,
        })

    now = datetime.utcnow()
    expires_at = now + timedelta(minutes=CONFIRMATION_MINUTES)

    confirmation_id = str(uuid.uuid4())

    order = Order(
        user_id=current_user.id,
        status="PENDING_CONFIRMATION",
        total_amount=subtotal,
        confirmation_id=confirmation_id,
        confirmation_expires_at=expires_at,
    )

    db.add(order)
    db.flush()

    for cart_item in cart.items:
        dish = cart_item.dish

        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=cart_item.quantity,
                unit_price=dish.price,
            )
        )

    db.commit()

    return {
        "confirmation_id": confirmation_id,
        "confirmation_expires_at": expires_at,
        "restaurant_name": restaurant.name,
        "items": items,
        "item_count": item_count,
        "subtotal": subtotal,
        "requires_extra_confirmation": subtotal > HIGH_VALUE_LIMIT,
        "message": (
            "Additional confirmation required because the order "
            "exceeds ₹2,000."
            if subtotal > HIGH_VALUE_LIMIT
            else "Review your order and confirm before placing it."
        ),
    }
@router.post("/confirm", response_model=OrderResponse)
def place_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Find this user's pending order using the confirmation ID.
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(
            Order.confirmation_id == request.confirmation_id,
            Order.user_id == current_user.id,
            Order.status == "PENDING_CONFIRMATION",
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Invalid or already-used confirmation ID",
        )

    # Check confirmation expiry.
    now = datetime.utcnow()

    if (
        not order.confirmation_expires_at
        or order.confirmation_expires_at <= now
    ):
        order.status = "EXPIRED"
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Please preview your order again.",
        )

    # Require additional confirmation for orders above ₹2,000.
    if order.total_amount > HIGH_VALUE_LIMIT and not request.high_value_confirmed:
        raise HTTPException(
            status_code=400,
            detail="This order exceeds ₹2,000. Extra confirmation is required.",
        )

    # The user's cart must still exist and match the preview.
    cart = get_user_cart(db, current_user.id)

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty. Please preview your order again.",
        )

    preview_items = sorted(
        (item.dish_id, item.quantity, item.unit_price)
        for item in order.items
    )

    current_items = []
    restaurant = None

    for cart_item in cart.items:
        dish = cart_item.dish

        if not dish or not dish.restaurant:
            raise HTTPException(
                status_code=400,
                detail="A dish or its restaurant is no longer available.",
            )

        if not check_diet(current_user, dish):
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} violates your dietary preference.",
            )

        if not check_allergens(current_user, dish):
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} contains an allergen in your profile.",
            )

        if not dish.restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="The restaurant is currently closed.",
            )

        restaurant = dish.restaurant
        current_items.append(
            (dish.id, cart_item.quantity, dish.price)
        )

    if sorted(current_items) != preview_items:
        raise HTTPException(
            status_code=400,
            detail="Your cart changed after preview. Please preview the order again.",
        )

    # Place the order.
    order.status = "PLACED"
    cart.items.clear()

    db.commit()
    db.refresh(order)

    items = [
        OrderItemResponse(
            dish_id=item.dish_id,
            dish_name=item.dish_name,
            quantity=item.quantity,
            unit_price=item.unit_price,
            total_price=item.quantity * item.unit_price,
        )
        for item in order.items
    ]

    return OrderResponse(
        order_id=order.id,
        status=order.status,
        restaurant_name=restaurant.name,
        items=items,
        item_count=sum(item.quantity for item in order.items),
        total_amount=order.total_amount,
        created_at=order.created_at,
    )

@router.post("/place", response_model=OrderResponse)
def place_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Find the confirmation belonging to this user
    order = (
        db.query(Order)
        .filter(
            Order.confirmation_id == request.confirmation_id,
            Order.user_id == current_user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Invalid confirmation ID"
        )

    if order.status != "PENDING_CONFIRMATION":
        raise HTTPException(
            status_code=400,
            detail="This order has already been processed"
        )

    # Check confirmation expiry
    now = datetime.utcnow()

    if (
        not order.confirmation_expires_at
        or order.confirmation_expires_at < now
    ):
        order.status = "EXPIRED"
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Please preview your cart again."
        )

    # Check the current cart
    cart = get_user_cart(db, current_user.id)

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    # Compare the cart with the original preview
    preview_items = {
        (item.dish_id, item.quantity, item.unit_price)
        for item in order.items
    }

    current_items = {
        (item.dish.id, item.quantity, item.dish.price)
        for item in cart.items
        if item.dish
    }

    if preview_items != current_items:
        order.status = "INVALIDATED"
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Cart changed after preview. Please preview your order again."
        )

    # Recheck dietary restrictions and restaurant availability
    restaurant = None

    for cart_item in cart.items:
        dish = cart_item.dish

        if not dish:
            raise HTTPException(
                status_code=400,
                detail="A dish is no longer available"
            )

        if not check_diet(current_user, dish):
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} violates your dietary preference"
            )

        if not check_allergens(current_user, dish):
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} contains an allergen in your profile"
            )

        if not dish.restaurant or not dish.restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="Restaurant is currently closed"
            )

        restaurant = dish.restaurant

    # Require additional confirmation for orders above ₹2,000
    if order.total_amount > HIGH_VALUE_LIMIT:
        if not request.high_value_confirmed:
            raise HTTPException(
                status_code=400,
                detail="Additional confirmation is required for orders above ₹2,000."
            )

    # Mark order as placed
    order.status = "PLACED"

    response_items = [
        {
            "dish_id": item.dish_id,
            "dish_name": item.dish_name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "total_price": item.quantity * item.unit_price,
        }
        for item in order.items
    ]

    response = {
        "order_id": order.id,
        "status": order.status,
        "restaurant_name": restaurant.name,
        "items": response_items,
        "item_count": sum(item.quantity for item in order.items),
        "total_amount": order.total_amount,
        "created_at": order.created_at,
    }

    # Empty the cart after successful placement
    cart.items.clear()

    db.commit()
    db.refresh(order)

    return response
# 1. Get logged-in user's order history
@router.get("/", response_model=OrderHistoryResponse)
def get_order_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    orders = (
        db.query(Order)
        .filter(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )

    return {
        "orders": [
            build_order_response(db, order)
            for order in orders
        ],
        "total_orders": len(orders),
    }


# 2. Get individual order details
@router.get("/{order_id}", response_model=OrderResponse)
def get_order_details(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == current_user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return build_order_response(db, order)


# 3. Cancel an order
@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == current_user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status != "PLACED":
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be cancelled because its status is {order.status}"
        )

    order.status = "CANCELLED"
    db.commit()
    db.refresh(order)

    return build_order_response(db, order)

# Delivery status progression
DELIVERY_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]


@router.post("/{order_id}/simulate-next", response_model=OrderResponse)
def simulate_delivery_status(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == current_user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Cancelled orders cannot be progressed"
        )

    if order.status not in DELIVERY_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot progress order with status {order.status}"
        )

    current_index = DELIVERY_STATUSES.index(order.status)

    if current_index == len(DELIVERY_STATUSES) - 1:
        raise HTTPException(
            status_code=400,
            detail="Order has already been delivered"
        )

    order.status = DELIVERY_STATUSES[current_index + 1]

    db.commit()
    db.refresh(order)

    return build_order_response(db, order)
