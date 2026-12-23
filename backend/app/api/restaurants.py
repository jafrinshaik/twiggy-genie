
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.restaurant_service import search_restaurants


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)


@router.get("/")
def get_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool | None = None,
    max_price: int | None = Query(default=None, ge=0),
    min_rating: float | None = Query(
        default=None, ge=0, le=5
    ),
    max_eta: int | None = Query(default=None, ge=0),
    user_lat: float | None = Query(
        default=None, ge=-90, le=90
    ),
    user_lng: float | None = Query(
        default=None, ge=-180, le=180
    ),
    db: Session = Depends(get_db)
):
    results = search_restaurants(
        db=db,
        city=city,
        cuisine=cuisine,
        veg_only=veg_only,
        max_price=max_price,
        min_rating=min_rating,
        max_eta=max_eta,
        user_lat=user_lat,
        user_lng=user_lng
    )

    return {
        "count": len(results),
        "restaurants": results
    }
