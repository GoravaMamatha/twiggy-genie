import logging
logger = logging.getLogger(__name__)
import traceback
from fastapi import HTTPException
from mcp.server import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
import os
from pydantic import AnyHttpUrl

from backend.database import SessionLocal
from backend.auth import decode_access_token


from backend.commerce import (
    search_restaurants as commerce_search_restaurants,
    get_menu as commerce_get_menu,
    add_to_cart as commerce_add_to_cart,
    update_cart_item as commerce_update_cart_item,
    remove_from_cart as commerce_remove_from_cart,
    view_cart as commerce_view_cart,
    preview_order as commerce_preview_order,
    place_order as commerce_place_order,
    track_order as commerce_track_order,
    cancel_order as commerce_cancel_order,
    acknowledge_high_value_order as commerce_acknowledge_high_value_order,
)



MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("PORT", os.getenv("MCP_PORT", "8003")))
MCP_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8003/mcp")


# 1. Verify JWT tokens issued by our FastAPI application

class TwiggyTokenVerifier(TokenVerifier):

    async def verify_token(self, token: str) -> AccessToken | None:

        payload = decode_access_token(token)

        if not payload:
            print("MCP AUTH DEBUG: JWT verification failed")
            return None

        user_id = payload.get("sub")

        if not user_id:
            print("MCP AUTH DEBUG: Missing subject")
            return None

        try:
            int(user_id)
        except (ValueError, TypeError):
            print("MCP AUTH DEBUG: Invalid user ID")
            return None

        print("MCP AUTH DEBUG: Valid JWT for user", user_id)

        return AccessToken(
            token=token,
            client_id="twiggy-genie-api",
            scopes=["user"],
            subject=str(user_id),
            expires_at=payload.get("exp"),
            claims=payload
        )


    


# 2. Configure authenticated MCP server
mcp = MCPServer(
    "Twiggy Genie",
    version="1.0.0",
    token_verifier=TwiggyTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl(
            os.getenv("API_BASE_URL", "http://127.0.0.1:8002")
        ),
        resource_server_url=AnyHttpUrl(MCP_URL),
        required_scopes=["user"],
        validate_token_resource=False
    )
)


# 3. Get the authenticated user's ID from the verified token

def get_authenticated_user_id() -> int:
    """Get the user ID from the authenticated MCP access token."""

    access_token = get_access_token()

    if access_token is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        return int(access_token.subject)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid authenticated user ID"
        )


@mcp.tool()
def search_restaurants(
    city: str,
    cuisine: str = "",
    dish_name: str = "",
    restaurant_name: str = ""
):
    """Search restaurants by city, cuisine, dish name or restaurant name."""

    user_id = get_authenticated_user_id()
    db = SessionLocal()

    try:
        return commerce_search_restaurants(
            db,
            city,
            cuisine if cuisine else None,
            user_id,
            dish_name if dish_name else None,
            restaurant_name if restaurant_name else None
        )
    finally:
        db.close()





# 5. Get restaurant menu
@mcp.tool()
def get_menu(restaurant_id: str):
    """Get the menu of a restaurant."""

    get_authenticated_user_id()

    db = SessionLocal()

    try:
        return commerce_get_menu(db, restaurant_id)
    finally:
        db.close()


# 6. Add dish to authenticated user's cart



@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    action: str = "add"
):
    """
    Add a dish, set its exact quantity, or remove it
    from the authenticated user's cart.

    action:
    - add: add the requested quantity
    - set: set an existing item's exact quantity
    - remove: remove the item
    """

    db = None

    try:
        user_id = get_authenticated_user_id()
        db = SessionLocal()

        if action == "add":
            return commerce_add_to_cart(
                db, user_id, dish_id, quantity
            )

        elif action == "set":
            return commerce_update_cart_item(
                db, user_id, dish_id, quantity
            )

        elif action == "remove":
            return commerce_remove_from_cart(
                db, user_id, dish_id
            )

        else:
            return {
                "success": False,
                "message": "Invalid action. Use add, set, or remove."
            }

    except HTTPException as exc:
        return {
            "success": False,
            "message": str(exc.detail)
        }

    except Exception as exc:
        logger.exception("Unexpected error in add_to_cart")
        return {
            "success": False,
            "message": "Unable to modify cart."
        }

    finally:
        if db is not None:
            db.close()


    


# 7. View authenticated user's cart
@mcp.tool()
def view_cart():

    """View the authenticated user's cart."""

    user_id = get_authenticated_user_id()
    db = SessionLocal()

    try:
        return commerce_view_cart(db, user_id)
    finally:
        db.close()


# 8. Preview authenticated user's order
@mcp.tool()
def preview_order():

    """Preview the authenticated user's order."""

    user_id = get_authenticated_user_id()
    db = SessionLocal()

    try:
        return commerce_preview_order(db, user_id)
    except Exception as exc:
        import traceback
        traceback.print_exc()

        return {
            "success": False,
            "error": repr(exc),
            "detail": getattr(exc, "detail", str(exc))
        }
    finally:
        db.close()


# 9. Place order using a valid confirmation ID


@mcp.tool()
def place_order(
    confirmation_id: str,
    action: str = "place"
):
    """
    Record high-value acknowledgement or place an order.

    action:
    - acknowledge: record explicit high-value acknowledgement
    - place: place the order after normal confirmation
    """

    db = None

    try:
        user_id = get_authenticated_user_id()
        db = SessionLocal()

        if action == "acknowledge":
            return commerce_acknowledge_high_value_order(
                db,
                user_id,
                confirmation_id
            )

        elif action == "place":
            return commerce_place_order(
                db,
                user_id,
                confirmation_id
            )

        else:
            return {
                "success": False,
                "message": "Invalid action. Use acknowledge or place."
            }

    except HTTPException as exc:
        logger.warning(
            "Order action rejected for user %s: %s",
            user_id if "user_id" in locals() else "unknown",
            exc.detail
        )
        return {
            "success": False,
            "message": str(exc.detail)
        }

    except Exception:
        logger.exception("Unexpected error in place_order")
        return {
            "success": False,
            "message": "Unable to process order action."
        }

    finally:
        if db is not None:
            db.close()

# 10. Track authenticated user's order

@mcp.tool()
def track_order(order_id: int):
    """Track an order belonging to the authenticated user."""

    db = None

    try:
        user_id = get_authenticated_user_id()
        db = SessionLocal()

        return commerce_track_order(
            db, user_id, order_id
        )

    except HTTPException as exc:
        return {
            "success": False,
            "message": exc.detail
        }

    except Exception as exc:
        print("TRACK ORDER ERROR:", repr(exc))
        return {
            "success": False,
            "message": "Unable to retrieve order details."
        }

    finally:
        if db is not None:
            db.close()



# 11. Cancel authenticated user's order
@mcp.tool()
def cancel_order(order_id: int):

    """Cancel an eligible order belonging to the authenticated user."""

    user_id = get_authenticated_user_id()
    db = SessionLocal()

    try:
        return commerce_cancel_order(
            db, user_id, order_id
        )
    finally:
        db.close()


if __name__ == "__main__":

    mcp.run(
        transport="streamable-http",
        host=MCP_HOST,
        port=MCP_PORT
    )
