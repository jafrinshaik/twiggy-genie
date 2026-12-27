
from sqlalchemy import Column, Integer, String, JSON
from sqlalchemy.orm import relationship

from app.database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=True)
    email = Column(String(150), unique=True, index=True, nullable=True)
    password_hash = Column(String(255), nullable=True)

    city = Column(String(100), nullable=False)
    address = Column(String(255), nullable=True)

    diet = Column(String(30), nullable=False)
    allergens = Column(JSON, default=list, nullable=False)
    default_budget = Column(Integer, default=500)

    created_at = Column(String(50))

    cart = relationship("Cart", back_populates="user", uselist=False)
    orders = relationship("Order", back_populates="user")
    chat_sessions = relationship(
        "ChatSession",
        backref="user",
        cascade="all, delete-orphan"
    )