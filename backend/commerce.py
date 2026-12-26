
import uuid
from datetime import datetime,timedelta,timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException
from backend.models import Restaurant, Dish, Cart, CartItem, User, Order, OrderItem, OrderConfirmation, HighValueConfirmation
from math import radians, sin, cos, sqrt, atan2, ceil
def normalize_allergen(allergen: str) -> str:
    allergen = allergen.strip().lower()

    # Handle common singular/plural differences
    if allergen.endswith("s"):
        allergen = allergen[:-1]

    return allergen


def calculate_distance_km(lat1, lng1, lat2, lng2):
    """Calculate straight-line distance using the Haversine formula."""

    earth_radius_km = 6371

    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlng / 2) ** 2
    )

    a = min(1, max(0, a))

    distance = 2 * earth_radius_km * atan2(
        sqrt(a),
        sqrt(1 - a)
    )

    return distance


def search_restaurants(
    db: Session,
    city: str,
    cuisine: str = None,
    user_id: int = None,
    dish_name: str = None,
    restaurant_name: str = None
):
    """
    Search restaurants by city, cuisine, or dish name.
    Calculate distance and estimated delivery time.
    """

    query = db.query(Restaurant).filter(
        Restaurant.city.ilike(f"%{city}%")
    )
    if restaurant_name:
        query = query.filter(
            Restaurant.name.ilike(f"%{restaurant_name}%")
        )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    # Filter restaurants that serve the requested dish
    if dish_name:
        query = query.join(
            Restaurant.dishes
        ).filter(
            Dish.name.ilike(f"%{dish_name}%")
        ).distinct()

    restaurants = query.order_by(
        Restaurant.rating.desc()
    ).all()

    # Get customer coordinates
    user = None

    if user_id is not None:
        user = db.query(User).filter(
            User.id == user_id
        ).first()

    results = []

    for restaurant in restaurants:

        distance_km = None
        travel_minutes = None
        prep_minutes = None
        delivery_eta_minutes = None

        prep_times = [
            dish.prep_minutes
            for dish in restaurant.dishes
            if dish.prep_minutes is not None
        ]

        if prep_times:
            prep_minutes = ceil(
                sum(prep_times) / len(prep_times)
            )

        if (
            user
            and user.lat is not None
            and user.lng is not None
            and restaurant.lat is not None
            and restaurant.lng is not None
        ):
            distance = calculate_distance_km(
                user.lat,
                user.lng,
                restaurant.lat,
                restaurant.lng
            )

            distance_km = round(distance, 2)

            travel_minutes = ceil(
                (distance / 20) * 60
            )

        if (
            prep_minutes is not None
            and travel_minutes is not None
        ):
            delivery_eta_minutes = (
                prep_minutes + travel_minutes
            )

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "distance_km": distance_km,
            "prep_minutes": prep_minutes,
            "travel_minutes": travel_minutes,
            "delivery_eta_minutes": delivery_eta_minutes
        })

    return results

def get_menu(
    db: Session,
    restaurant_id: str
):
    """
    Retrieve all dishes for a restaurant.
    """

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        return {
            "error": "Restaurant not found"
        }

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).all()

    return {
        "restaurant": restaurant.name,
        "restaurant_id": restaurant.id,
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating
            }
            for dish in dishes
        ]
    }
def add_to_cart(db: Session, user_id: int, dish_id: str, quantity: int = 1):

    if quantity < 1:
        raise HTTPException(status_code=400, detail="Quantity must be at least 1")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")
    # Check whether the restaurant is open
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail=f"{restaurant.name} is currently closed. You cannot add items from this restaurant."
        )
    # Diet safety checks
    if user.diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(status_code=400, detail="This dish is not vegetarian")

    if user.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(status_code=400, detail="This dish is not Jain-friendly")

    if user.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(status_code=400, detail="This dish is not suitable for eggetarians")

    # Allergen safety check
    user_allergens = {
        normalize_allergen(a)
        for a in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.allergens or [])
    }

    unsafe_allergens = user_allergens.intersection(dish_allergens)
    if unsafe_allergens:
        raise HTTPException(
            status_code=400,
            detail=f"Dish contains your restricted allergen: {', '.join(unsafe_allergens)}"
        )

    # Find or create cart
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    # Add dish to cart
    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish_id,
            quantity=quantity
        )
        db.add(cart_item)

    db.commit()

    return {
        "message": "Dish added to cart successfully",
        "dish": dish.name,
        "quantity": cart_item.quantity,
        "unit_price": dish.price,
        "total_price": dish.price * cart_item.quantity
    }

def update_cart_item(db: Session, user_id: int, dish_id: str, quantity: int):

    if quantity < 1:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be at least 1"
        )

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    dish = db.query(Dish).filter(Dish.id == dish_id).first()

    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")

    # Diet safety checks
    if user.diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(status_code=400, detail="This dish is not vegetarian")

    if user.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(status_code=400, detail="This dish is not Jain-friendly")

    if user.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(status_code=400, detail="This dish is not suitable for eggetarians")

    # Allergen safety check
    user_allergens = {
        normalize_allergen(a)
        for a in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.allergens or [])
    }
    unsafe_allergens = user_allergens.intersection(dish_allergens)

    if unsafe_allergens:
        raise HTTPException(
            status_code=400,
            detail=f"Dish contains your restricted allergen: {', '.join(unsafe_allergens)}"
        )

    # Find user's cart
    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Find existing cart item
    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart"
        )

    # Set exact quantity
    cart_item.quantity = quantity

    db.commit()
    db.refresh(cart_item)

    return {
        "success": True,
        "message": "Cart quantity updated successfully",
        "dish": dish.name,
        "quantity": cart_item.quantity,
        "unit_price": dish.price,
        "total_price": dish.price * cart_item.quantity
    }
def remove_from_cart(db: Session, user_id: int, dish_id: str):

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Your cart is empty"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart"
        )

    dish = db.query(Dish).filter(
        Dish.id == dish_id
    ).first()

    dish_name = dish.name if dish else "Selected dish"

    db.delete(cart_item)
    db.commit()

    return {
        "success": True,
        "message": f"{dish_name} removed from your cart"
    }
def view_cart(db: Session, user_id: int):

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    cart = db.query(Cart).filter(Cart.user_id == user_id).first()

    if not cart:
        return {
            "items": [],
            "total": 0,
            "message": "Your cart is empty"
        }

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    items = []
    total = 0

    for item in cart_items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()

        if dish:
            item_total = dish.price * item.quantity
            total += item_total

            items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": item.quantity,
                "unit_price": dish.price,
                "item_total": item_total
            })

    return {
        "user_id": user_id,
        "items": items,
        "total": round(total, 2)
    }
def preview_order(db: Session, user_id: int):

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    cart = db.query(Cart).filter(Cart.user_id == user_id).first()

    if not cart:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not cart_items:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    items = []
    total = 0
    restaurants = set()
    maximum_prep_time = 0

    for item in cart_items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()

        if not dish:
            raise HTTPException(status_code=404, detail="Dish not found")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        if not restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail=f"{restaurant.name} is currently closed"
            )

        restaurants.add(restaurant.name)
        if dish.prep_minutes is not None:
            maximum_prep_time = max(
                maximum_prep_time,
                dish.prep_minutes
            )

        item_total = dish.price * item.quantity
        total += item_total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant": restaurant.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "item_total": item_total
        })

    if len(restaurants) > 1:
        raise HTTPException(
            status_code=400,
            detail="Please order from one restaurant at a time"
        )

    if total > user.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order exceeds your budget of ₹{user.budget}"
        )

    

    confirmation_id = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    cart_snapshot = sorted(
    [
        {
            "dish_id": item["dish_id"],
            "quantity": item["quantity"],
            "price": round(item["unit_price"], 2)
        }
        for item in items
    ],
    key=lambda x: x["dish_id"]
    )
    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user_id,
        total=total,
        cart_snapshot=cart_snapshot,
        expires_at=expires_at,
        used=False
        )

    db.add(confirmation)
    db.commit()

    return {
        "message": "Order preview created. Please confirm before placing the order.",
        "confirmation_id": confirmation_id,
        "items": items,
        "total": round(total, 2),
        "estimated_prep_minutes": maximum_prep_time,
        "expires_at": expires_at.isoformat()
    }

def place_order(db, user_id: int, confirmation_id: str):

    # 1. Find the confirmation record
    confirmation = db.query(OrderConfirmation).filter(
        OrderConfirmation.confirmation_id == confirmation_id
    ).first()

    if not confirmation:
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation ID"
        )

    # 2. Check that confirmation belongs to this user
    if confirmation.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail="This confirmation does not belong to this user"
        )

    # 3. Check whether confirmation was already used
    if confirmation.used:
        raise HTTPException(
            status_code=400,
            detail="Confirmation has already been used"
        )

    # 4. Check confirmation expiry
    now = datetime.now(timezone.utc)
    expiry = confirmation.expires_at

    # SQLite may return a datetime without timezone information
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if now > expiry:
        raise HTTPException(
            status_code=400,
            detail="Confirmation has expired. Preview your order again."
        )

    # 5. Find the user's cart
    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if not cart:
        raise HTTPException(status_code=400, detail="Cart not found")

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    # 6. Calculate the current cart total
    total = 0
    order_items_data = []

    for item in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(
                status_code=400,
                detail=f"Dish {item.dish_id} not found"
            )

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="Restaurant is closed or unavailable"
            )

        user = db.query(User).filter(User.id == user_id).first()

        # Recheck diet restrictions
        if user.diet == "veg" and dish.veg_type != "veg":
            raise HTTPException(
                status_code=400,
                detail="Diet restriction violated"
            )

        if user.diet == "jain" and not dish.jain_friendly:
            raise HTTPException(
                status_code=400,
                detail="Jain diet restriction violated"
            )

        if user.diet == "eggetarian" and dish.veg_type == "nonveg":
            raise HTTPException(
                status_code=400,
                detail="Diet restriction violated"
            )

        # Recheck allergies
        user_allergens = {
            normalize_allergen(a)
            for a in (user.allergens or [])
        }

        dish_allergens = {
            normalize_allergen(a)
            for a in (dish.allergens or [])
        }

        if user_allergens.intersection(dish_allergens):
            raise HTTPException(
                status_code=400,
                detail="Allergy restriction violated"
            )

        item_total = round(dish.price * item.quantity, 2)
        total += item_total

        order_items_data.append({
            "dish_id": dish.id,
            "quantity": item.quantity,
            "price": dish.price
        })

    total = round(total, 2)
    # 7. Ensure cart has not changed since preview

    current_snapshot = sorted(
        [
            {
                "dish_id": item["dish_id"],
                "quantity": item["quantity"],
                "price": round(item["price"], 2)
            }
            for item in order_items_data
        ],
        key=lambda x: x["dish_id"]
    )

    if current_snapshot != confirmation.cart_snapshot:
        raise HTTPException(
            status_code=400,
            detail="Cart changed after preview. Please preview your order again."
        )

    if total != round(confirmation.total, 2):
        raise HTTPException(
            status_code=400,
            detail="Order total changed after preview. Please preview again."
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Check the user's budget
    if total > user.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order exceeds your budget of ₹{user.budget}"
        )

    # Require additional acknowledgement above ₹2,000
    if total > 2000:
        acknowledgement = db.query(HighValueConfirmation).filter(
            HighValueConfirmation.confirmation_id == confirmation_id,
            HighValueConfirmation.user_id == user_id
        ).first()

        if not acknowledgement:
            raise HTTPException(
                status_code=400,
                detail=(
                    "High-value order above ₹2,000 requires "
                    "additional explicit confirmation."
                )
            )
    
    # 8. Create the order
    new_order = Order(
        user_id=user_id,
        total=total,
        status="PLACED"
    )

    db.add(new_order)
    db.flush()

    # 9. Save individual order items
    for item in order_items_data:
        order_item = OrderItem(
            order_id=new_order.id,
            dish_id=item["dish_id"],
            quantity=item["quantity"],
            price=item["price"]
        )
        db.add(order_item)

    # 10. Mark confirmation as used
    confirmation.used = True

    # 11. Clear the cart
    for item in cart_items:
        db.delete(item)

    db.commit()
    db.refresh(new_order)

    return {
        "message": "Order placed successfully!",
        "order_id": new_order.id,
        "status": new_order.status,
        "total": new_order.total
    }
def acknowledge_high_value_order(
    db,
    user_id: int,
    confirmation_id: str
):
    """Record explicit acknowledgement for an order above ₹2,000."""

    confirmation = db.query(OrderConfirmation).filter(
        OrderConfirmation.confirmation_id == confirmation_id,
        OrderConfirmation.user_id == user_id
    ).first()

    if not confirmation:
        raise HTTPException(
            status_code=404,
            detail="Order preview not found."
        )

    if confirmation.used:
        raise HTTPException(
            status_code=400,
            detail="This order confirmation has already been used."
        )

    now = datetime.now(timezone.utc)
    expiry = confirmation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if now > expiry:
        raise HTTPException(
            status_code=400,
            detail="Order preview has expired. Please preview again."
        )

    if confirmation.total <= 2000:
        raise HTTPException(
            status_code=400,
            detail="Additional acknowledgement is only required for orders above ₹2,000."
        )

    existing = db.query(HighValueConfirmation).filter(
        HighValueConfirmation.confirmation_id == confirmation_id,
        HighValueConfirmation.user_id == user_id
    ).first()

    if existing:
        return {
            "success": True,
            "message": "High-value order acknowledgement already recorded."
        }

    acknowledgement = HighValueConfirmation(
        confirmation_id=confirmation_id,
        user_id=user_id
    )

    db.add(acknowledgement)
    db.commit()

    return {
        "success": True,
        "message": "High-value order acknowledgement recorded.",
        "confirmation_id": confirmation_id,
        "acknowledged": True
    }

def simulate_order_lifecycle(db, user_id: int, order_id: int):
    """Advance an order through its delivery lifecycle."""

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    lifecycle = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Cancelled orders cannot be advanced."
        )

    if order.status not in lifecycle:
        raise HTTPException(
            status_code=400,
            detail="Invalid order status."
        )

    current_index = lifecycle.index(order.status)

    if current_index == len(lifecycle) - 1:
        return {
            "message": "Order is already delivered.",
            "order_id": order.id,
            "status": order.status
        }

    order.status = lifecycle[current_index + 1]

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully.",
        "order_id": order.id,
        "status": order.status
    }

def track_order(db, user_id: int, order_id: int):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "message": "Order details retrieved successfully",
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "created_at": order.created_at
    }

def cancel_order(db, user_id: int, order_id: int):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=400,
            detail="Order cannot be cancelled at this stage"
        )

    order.status = "CANCELLED"

    db.commit()
    db.refresh(order)

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }


