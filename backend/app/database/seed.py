
import json
from pathlib import Path

from app.database.connection import SessionLocal, create_tables
import json
from pathlib import Path

from app.database.connection import SessionLocal, create_tables
from app.models.restaurant import Restaurant
from app.models.dish import Dish


BASE_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = BASE_DIR / "dataset"


def load_json(filename):
    file_path = DATASET_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    create_tables()

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    db = SessionLocal()

    try:
        # Insert or update restaurants
        for item in restaurants:
            db.merge(Restaurant(**item))

        db.flush()

        # Insert or update dishes
        restaurant_ids = {
            restaurant.id
            for restaurant in db.query(Restaurant.id).all()
        }

        for item in dishes:
            if item["restaurant_id"] not in restaurant_ids:
                raise ValueError(
                    f"Unknown restaurant ID: {item['restaurant_id']}"
                )

            db.merge(Dish(**item))

        db.commit()

        restaurant_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()

        print("\n========== DATABASE SEED SUCCESS ==========")
        print(f"Restaurants loaded: {restaurant_count}")
        print(f"Dishes loaded: {dish_count}")
        print("===========================================\n")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
