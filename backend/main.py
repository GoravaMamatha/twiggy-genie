import uuid
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Literal
from fastapi.responses import StreamingResponse
from backend.database import Base, engine, SessionLocal
from backend.models import User
from backend.seed import seed_database

from backend.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)

from backend.schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    EvalTokenRequest
)

from backend.commerce import (
    search_restaurants,
    get_menu,
    add_to_cart,
    view_cart,
    preview_order,
    place_order,
    track_order,
    cancel_order,
    simulate_order_lifecycle
)

app = FastAPI(title="Twiggy Genie API")
@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)
    seed_database()
frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://127.0.0.1:5500,http://localhost:5500"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in frontend_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
class ChatMessage(BaseModel):
    role: Literal["user", "model"]
    text: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = Field(default_factory=list)


# Database connection
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Register user
@app.post("/api/auth/register", response_model=UserResponse)
def register_user(user_data: UserRegister, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        address=user_data.address,
        lat=user_data.lat,
        lng=user_data.lng,
        diet=user_data.diet,
        allergens=user_data.allergens,
        city=user_data.city,
        budget=user_data.budget
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# Login user
@app.post("/api/auth/login", response_model=TokenResponse)
def login_user(user_data: UserLogin, db: Session = Depends(get_db)):

    user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if not user or not verify_password(
        user_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token({
        "sub": str(user.id)
    })

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# Get current user profile



security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    payload = decode_access_token(token)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid token user ID"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


@app.get("/api/auth/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user



@app.get("/")
def home():
    return {"message": "Welcome to Twiggy Genie API"}
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Twiggy Genie API is running"
    }
@app.get("/api/restaurants")
def restaurant_search(
    city: str = "Bengaluru",
    cuisine: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return search_restaurants(db, city, cuisine, current_user.id)


@app.get("/api/restaurants/{restaurant_id}/menu")
def restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_menu(db, restaurant_id)



@app.post("/api/cart/add")
def cart_add(
    user_id: int,
    dish_id: str,
    quantity: int = 1,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another user's cart"
        )

    return add_to_cart(db, user_id, dish_id, quantity)


@app.get("/api/cart/{user_id}")
def cart_view(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another user's cart"
        )

    return view_cart(db, user_id)


@app.post("/api/order/preview/{user_id}")
def order_preview(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another user's order"
        )

    return preview_order(db, user_id)

@app.post("/api/order/place/{user_id}")
def order_place(
    user_id: int,
    confirmation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return place_order(db, user_id, confirmation_id)
@app.get("/api/order/track/{user_id}/{order_id}")
def order_track(
    user_id: int,
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return track_order(db, user_id, order_id)
@app.post("/api/order/cancel/{user_id}/{order_id}")
def order_cancel(
    user_id: int,
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return cancel_order(db, user_id, order_id)

@app.post("/api/order/simulate/{order_id}")
def simulate_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return simulate_order_lifecycle(
        db,
        current_user.id,
        order_id
    )

@app.post("/api/eval/token")
def create_eval_token(
    profile: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    # Create a unique evaluation user
    unique_email = f"eval_{uuid.uuid4().hex}@example.com"

    user = User(
        name="Evaluation User",
        email=unique_email,
        password_hash=uuid.uuid4().hex,
        address=profile.city,
        lat=profile.lat,
        lng=profile.lng,
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    # Generate JWT token for this user
    token = create_access_token({
        "sub": str(user.id),
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
        "lat": user.lat,
        "lng": user.lng
    })

    return {"token": token}
from backend.agent import chat_with_genie




@app.post("/api/chat")
async def genie_chat(
    request: ChatRequest,
    authorization: str = Header(...),
    current_user: User = Depends(get_current_user)
):
    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header"
        )

    access_token = authorization.replace("Bearer ", "", 1)

    history = [
        item.model_dump()
        for item in request.history
    ]

    reply = await chat_with_genie(
        request.message,
        history,
        access_token
    )

    return {
        "reply": reply
    }
@app.post("/api/chat/stream")
async def genie_chat_stream(
    request: ChatRequest,
    authorization: str = Header(...),
    current_user: User = Depends(get_current_user)
):
    import asyncio
    import json

    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header"
        )

    access_token = authorization.replace("Bearer ", "", 1)

    history = [
        item.model_dump()
        for item in request.history
    ]

    async def event_generator():
        trace = []

        task = asyncio.create_task(
            chat_with_genie(
                request.message,
                history,
                access_token,
                trace
            )
        )

        sent_count = 0

        try:
            while not task.done() or sent_count < len(trace):
                while sent_count < len(trace):
                    event = trace[sent_count]
                    sent_count += 1

                    yield (
                        "event: trace\n"
                        f"data: {json.dumps(event)}\n\n"
                    )

                if not task.done():
                    await asyncio.sleep(0.1)

            reply = await task

            yield (
                "event: reply\n"
                f"data: {json.dumps({'reply': reply})}\n\n"
            )

        except Exception as exc:
            import traceback
            traceback.print_exc()

            error_details = "".join(
                traceback.format_exception(exc)
            )
            if "RESOURCE_EXHAUSTED" in error_details or "429" in error_details:
                message = (
                    "Genie is temporarily unavailable because the "
                    "Gemini API daily request quota has been exhausted. "
                    "Please try again after the quota resets."
                )
            else:
                message = "Something went wrong. Please try again."

            yield (
                "event: reply\n"
                f"data: {json.dumps({'reply': message})}\n\n"
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
