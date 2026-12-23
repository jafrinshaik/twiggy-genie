
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.restaurant_service import get_restaurant_menu


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menus"]
)


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg_only: bool | None = None,
    max_price: int | None = Query(default=None, ge=0),
    db: Session = Depends(get_db)
):
    menu = get_restaurant_menu(
        db=db,
        restaurant_id=restaurant_id,
        veg_only=veg_only,
        max_price=max_price
    )

    if menu is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return menu
