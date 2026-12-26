
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    ForeignKey, JSON, DateTime
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from backend.database import Base


# 1. Restaurants table
class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    cuisine = Column(String)
    description = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer)

    dishes = relationship("Dish", back_populates="restaurant")


# 2. Dishes table
class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True)
    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    veg_type = Column(String)
    jain_friendly = Column(Boolean)
    spice_level = Column(Integer)
    allergens = Column(JSON)
    price = Column(Float)
    prep_minutes = Column(Integer)
    rating = Column(Float)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )


# 3. Users table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    address = Column(String)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    diet = Column(String, nullable=False)
    allergens = Column(JSON, default=list)
    city = Column(String, nullable=False)
    budget = Column(Float, default=500)


# 4. Carts table
class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)


# 5. Cart items table
class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True)
    cart_id = Column(Integer, ForeignKey("carts.id"))
    dish_id = Column(String, ForeignKey("dishes.id"))
    quantity = Column(Integer, default=1)


# 6. Orders table
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    total = Column(Float, nullable=False)
    status = Column(String, default="PLACED")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )


# 7. Order items table
class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    dish_id = Column(String, ForeignKey("dishes.id"))
    quantity = Column(Integer, default=1)
    price = Column(Float, nullable=False)
class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(Integer, primary_key=True, index=True)
    confirmation_id = Column(String, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    total = Column(Float)
    cart_snapshot = Column(JSON)
    expires_at = Column(DateTime)
    used = Column(Boolean, default=False)
class HighValueConfirmation(Base):
    __tablename__ = "high_value_confirmations"

    id = Column(Integer, primary_key=True, index=True)

    confirmation_id = Column(
        String,
        unique=True,
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    acknowledged_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
