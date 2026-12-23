
from sqlalchemy import Column, String, Float, Integer, Boolean
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(20), primary_key=True)
    name = Column(String(150), nullable=False)
    city = Column(String(100), index=True)
    cuisine = Column(String(100), index=True)
    description = Column(String(1000))

    lat = Column(Float)
    lng = Column(Float)

    rating = Column(Float)
    open_hours = Column(String(50))
    is_open = Column(Boolean, default=True)

    price_band = Column(Integer)

    dishes = relationship(
        "Dish",
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )
