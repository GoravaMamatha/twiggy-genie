
import json
from pathlib import Path

from backend.database import Base, engine, SessionLocal
from backend.models import Restaurant, Dish


DATA_FOLDER = Path("data/raw")


def seed_database():

    # Create database tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Read restaurants
        with open(
            DATA_FOLDER / "restaurants.json",
            "r",
            encoding="utf-8"
        ) as file:
            restaurants = json.load(file)

        # Read dishes
        with open(
            DATA_FOLDER / "dishes.json",
            "r",
            encoding="utf-8"
        ) as file:
            dishes = json.load(file)

        # Insert restaurants
        for item in restaurants:
            existing = db.get(Restaurant, item["id"])

            if existing is None:
                db.add(Restaurant(**item))

        db.flush()

        # Insert dishes
        for item in dishes:
            existing = db.get(Dish, item["id"])

            if existing is None:
                db.add(Dish(**item))

        db.commit()

        print("Database seeding successful!")

        print(
            "Restaurants:",
            db.query(Restaurant).count()
        )

        print(
            "Dishes:",
            db.query(Dish).count()
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
