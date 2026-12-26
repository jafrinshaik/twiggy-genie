from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class OrderPreviewRequest(BaseModel):
    high_value_confirmed: bool = False


class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    confirmation_expires_at: datetime
    restaurant_name: str
    items: List[OrderItemResponse]
    item_count: int
    subtotal: int
    requires_extra_confirmation: bool
    message: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    high_value_confirmed: bool = False


class OrderResponse(BaseModel):
    order_id: int
    status: str
    restaurant_name: str
    items: List[OrderItemResponse]
    item_count: int
    total_amount: int
    created_at: datetime


class OrderHistoryResponse(BaseModel):
    orders: List[OrderResponse]
    total_orders: int