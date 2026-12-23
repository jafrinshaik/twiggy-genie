
from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy import (
    Column, Integer, String, ForeignKey, UniqueConstraint
)

from app.database.connection import Base


class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    user = relationship("User", back_populates="cart")

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True)

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False
    )

    dish_id = Column(
        String(20),
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(Integer, default=1, nullable=False)

    cart = relationship("Cart", back_populates="items")
    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint("cart_id", "dish_id"),
    )
