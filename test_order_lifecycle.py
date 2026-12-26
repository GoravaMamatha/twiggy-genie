
from backend.database import SessionLocal
from backend.commerce import simulate_order_lifecycle
from fastapi import HTTPException

db = SessionLocal()

try:
    order_id = 19
    user_id = 90

    for i in range(5):
        result = simulate_order_lifecycle(db, user_id, order_id)
        print(result)

except HTTPException as e:
    print("BLOCKED:", e.status_code, e.detail)

except Exception as e:
    print("ERROR:", repr(e))

finally:
    db.close()
