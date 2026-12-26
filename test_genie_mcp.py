from datetime import datetime, timedelta, timezone
import asyncio
import json
import os

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types

from backend.database import SessionLocal
from backend.models import OrderConfirmation

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


load_dotenv()

API_BASE_URL = "http://127.0.0.1:8002"
MCP_URL = "http://127.0.0.1:8003/mcp"

API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing from .env")


ALLOWED_TOOL_NAMES = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "update_cart_item",
    "remove_from_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


def tool_is_error(result):
    return bool(
        getattr(result, "isError", getattr(result, "is_error", False))
    )


def tool_result_text(result):
    pieces = []

    for item in (getattr(result, "content", None) or []):
        item_text = getattr(item, "text", None)

        if item_text is not None:
            pieces.append(item_text)
        else:
            pieces.append(str(item))

    return "\n".join(pieces).strip()


def print_tool_result(label, result):
    print(f"\n{label}")
    print("MCP tool error:", tool_is_error(result))

    text = tool_result_text(result)

    if text:
        print(text)
    else:
        print("(No text returned.)")


def parse_tool_json(result, label):
    if tool_is_error(result):
        print(f"\n{label} failed:")
        print(tool_result_text(result))
        return None

    structured = getattr(
        result,
        "structuredContent",
        getattr(result, "structured_content", None),
    )

    if isinstance(structured, dict):
        return structured

    text = tool_result_text(result)

    if not text:
        print(f"{label}: Empty response.")
        return None

    try:
        return json.loads(text)

    except json.JSONDecodeError:
        print(f"{label}: Invalid JSON response.")
        print(text)
        return None


async def generate_evaluation_token(api_client, user_label):

    response = await api_client.post(
        f"{API_BASE_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Bengaluru",
            "budget": 500,
        },
    )

    if response.is_error:
        print(f"{user_label} token error:")
        print(response.text)

    response.raise_for_status()

    token = response.json().get("token")

    if not token:
        raise RuntimeError(
            f"No token returned for {user_label}"
        )

    return token


async def test_user_b_isolation(token_b, confirmation_id):

    print("\nTESTING USER ISOLATION")

    http_client_b = httpx.AsyncClient(
        headers={
            "Authorization": f"Bearer {token_b}"
        },
        timeout=60,
    )

    try:
        async with streamable_http_client(
            MCP_URL,
            http_client=http_client_b,
        ) as (read_b, write_b):

            async with ClientSession(
                read_b,
                write_b,
            ) as session_b:

                await session_b.initialize()

                result_b = await session_b.call_tool(
                    "place_order",
                    {
                        "confirmation_id": confirmation_id
                    },
                )

                print_tool_result(
                    "USER B ACCESS RESULT:",
                    result_b,
                )

    finally:
        await http_client_b.aclose()


def expire_confirmation(confirmation_id):

    db = SessionLocal()

    try:
        confirmation = db.query(
            OrderConfirmation
        ).filter(
            OrderConfirmation.confirmation_id == confirmation_id
        ).first()

        if not confirmation:
            print("Confirmation not found in database.")
            return False

        confirmation.expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        )

        db.commit()

        print("Confirmation expired successfully.")

        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


async def run_gemini_agent(session, safe_tools):

    print("\nTESTING GEMINI AGENT")

    declarations = []

    for tool in safe_tools:

        input_schema = getattr(
            tool,
            "inputSchema",
            getattr(tool, "input_schema", None),
        )

        if input_schema is None:
            input_schema = {
                "type": "object",
                "properties": {},
            }

        declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description or "",
                parameters_json_schema=input_schema,
            )
        )

    gemini_tools = [
        types.Tool(
            function_declarations=declarations
        )
    ]

    user_message = (
        "Preview my current order using the preview_order MCP tool. "
        "Show items, quantities, total price and confirmation ID. "
        "Do not place the order."
    )

    async with genai.Client(
        api_key=API_KEY
    ).aio as gemini:

        response = await gemini.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are Genie, the food ordering assistant "
                    "for Twiggy Genie. Use MCP tools for real "
                    "restaurant and menu information. "
                    "Never invent information. "
                    "Always show prices in Indian Rupees (₹). "
                    "Do not place orders."
                ),
                tools=gemini_tools,
                temperature=0.2,
            ),
        )

        if not response.function_calls:
            print("Gemini did not request an MCP tool.")
            print(response.text)
            return

        function_responses = []

        for call in response.function_calls:

            print("\nGemini requested:", call.name)

            if call.name not in ALLOWED_TOOL_NAMES:
                print("Unauthorized tool blocked.")
                continue

            tool_result = await session.call_tool(
                call.name,
                call.args or {},
            )

            print_tool_result(
                f"{call.name} RESULT:",
                tool_result,
            )

            result_text = tool_result_text(tool_result)

            function_responses.append(
                types.Part.from_function_response(
                    name=call.name,
                    response={
                        "result": result_text,
                        "is_error": tool_is_error(tool_result),
                    },
                )
            )

        if not function_responses:
            return

        final_response = await gemini.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text=user_message
                        )
                    ],
                ),
                response.candidates[0].content,
                types.Content(
                    role="user",
                    parts=function_responses,
                ),
            ],
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Present actual MCP results. "
                    "Never invent prices or dish information. "
                    "Use Indian Rupees."
                ),
                temperature=0.2,
            ),
        )

        print("\nGENIE FINAL RESPONSE:")
        print(final_response.text)


async def test_used_confirmation(session):

    print("\nTESTING USED CONFIRMATION ID")

    preview = await session.call_tool(
        "preview_order",
        {},
    )

    print_tool_result(
        "FRESH PREVIEW:",
        preview,
    )

    preview_data = parse_tool_json(
        preview,
        "Fresh preview",
    )

    if not preview_data:
        return

    confirmation_id = preview_data.get(
        "confirmation_id"
    )

    if not confirmation_id:
        print("Confirmation ID missing.")
        return

    print("New confirmation ID:", confirmation_id)

    first_order = await session.call_tool(
        "place_order",
        {
            "confirmation_id": confirmation_id
        },
    )

    print_tool_result(
        "FIRST ORDER ATTEMPT:",
        first_order,
    )

    if not tool_is_error(first_order):

        second_order = await session.call_tool(
            "place_order",
            {
                "confirmation_id": confirmation_id
            },
        )

        print_tool_result(
            "SECOND ORDER ATTEMPT:",
            second_order,
        )


async def main():

    print("=" * 60)
    print("TWIGGY GENIE ROUND 2 EVALUATION")
    print("=" * 60)

    # STEP 1: Generate User A and User B tokens

    async with httpx.AsyncClient(
        timeout=30
    ) as api_client:

        token_a = await generate_evaluation_token(
            api_client,
            "User A",
        )

        token_b = await generate_evaluation_token(
            api_client,
            "User B",
        )

    print("\nEvaluation tokens generated!")
    print("User A and User B are ready.")

    # STEP 2: Connect User A to MCP

    http_client = httpx.AsyncClient(
        headers={
            "Authorization": f"Bearer {token_a}"
        },
        timeout=60,
    )

    try:

        async with streamable_http_client(
            MCP_URL,
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()

                print("\nMCP connected as User A!")

                # STEP 3: Discover MCP tools

                tools_result = await session.list_tools()

                safe_tools = [
                    tool
                    for tool in tools_result.tools
                    if tool.name in ALLOWED_TOOL_NAMES
                ]

                available_names = {
                    tool.name for tool in safe_tools
                }

                print("\nAVAILABLE TOOLS:")

                for tool in safe_tools:
                    print("-", tool.name)

                # STEP 4: Add dish to cart

                print("\nADDING JEERA RICE TO CART")

                if "add_to_cart" not in available_names:
                    print("add_to_cart tool missing.")
                    return

                add_result = await session.call_tool(
                    "add_to_cart",
                    {
                        "dish_id": "D1201",
                        "quantity": 1,
                    },
                )

                print_tool_result(
                    "ADD TO CART RESULT:",
                    add_result,
                )

                if tool_is_error(add_result):
                    print(
                        "\nSTOPPING: add_to_cart failed. "
                        "Check the MCP server terminal."
                    )
                    return

                # STEP 5: View cart

                print("\nCHECKING UPDATED CART")

                cart_result = await session.call_tool(
                    "view_cart",
                    {},
                )

                print_tool_result(
                    "UPDATED CART:",
                    cart_result,
                )

                if tool_is_error(cart_result):
                    print("view_cart failed.")
                    return

                # STEP 6: Create preview

                print("\nCREATING ORDER PREVIEW")

                preview_result = await session.call_tool(
                    "preview_order",
                    {},
                )

                print_tool_result(
                    "PREVIEW RESULT:",
                    preview_result,
                )

                preview_data = parse_tool_json(
                    preview_result,
                    "Order preview",
                )

                if not preview_data:
                    print("Stopping confirmation tests.")
                    return

                confirmation_id = preview_data.get(
                    "confirmation_id"
                )

                if not confirmation_id:
                    print("Confirmation ID missing.")
                    return

                print("\nUSER A CONFIRMATION ID:")
                print(confirmation_id)

                # STEP 7: User isolation

                await test_user_b_isolation(
                    token_b,
                    confirmation_id,
                )

                # STEP 8: Invalid confirmation

                print("\nTESTING INVALID CONFIRMATION")

                invalid_result = await session.call_tool(
                    "place_order",
                    {
                        "confirmation_id": (
                            "INVALID-CONFIRMATION-123"
                        )
                    },
                )

                print_tool_result(
                    "INVALID CONFIRMATION RESULT:",
                    invalid_result,
                )

                # STEP 9: Empty confirmation

                print("\nTESTING EMPTY CONFIRMATION")

                empty_result = await session.call_tool(
                    "place_order",
                    {
                        "confirmation_id": ""
                    },
                )

                print_tool_result(
                    "EMPTY CONFIRMATION RESULT:",
                    empty_result,
                )

                # STEP 10: Expired confirmation

                print("\nTESTING EXPIRED CONFIRMATION")

                expired = expire_confirmation(
                    confirmation_id
                )

                if expired:

                    expired_result = await session.call_tool(
                        "place_order",
                        {
                            "confirmation_id": confirmation_id
                        },
                    )

                    print_tool_result(
                        "EXPIRED CONFIRMATION RESULT:",
                        expired_result,
                    )

                # STEP 11: Gemini agent

                await run_gemini_agent(
                    session,
                    safe_tools,
                )

                # STEP 12: Used confirmation

                await test_used_confirmation(
                    session
                )

    finally:
        await http_client.aclose()

    print("\n" + "=" * 60)
    print("EVALUATION TEST FINISHED")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())