
from pydantic import BaseModel, Field, ConfigDict


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=20)


class CartDishResponse(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    total_price: int
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


class CartResponse(BaseModel):
    cart_id: int | None
    restaurant_name: str | None
    items: list[CartDishResponse]
    item_count: int
    subtotal: int
