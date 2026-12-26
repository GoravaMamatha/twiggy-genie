from backend.database import SessionLocal
from backend.models import Cart, CartItem

db = SessionLocal()

try:
    cart = db.query(Cart).filter(Cart.user_id == 137).first()

    if cart:
        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        print("USER 137 CART:")
        print([(item.dish_id, item.quantity) for item in items])
    else:
        print("Cart is empty")

finally:
    db.close()