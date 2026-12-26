
import asyncio
import httpx2

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    print("Generating evaluation token...")

    async with httpx2.AsyncClient() as api_client:
        response = await api_client.post(
            "http://127.0.0.1:8002/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Vizianagaram",
                "budget": 500
            }
        )
        response.raise_for_status()
        token = response.json()["token"]

    print("Token generated successfully!")

    headers = {"Authorization": f"Bearer {token}"}

    async with httpx2.AsyncClient(headers=headers) as http_client:
        print("\nConnecting to authenticated MCP server...")

        async with streamable_http_client(
            "http://127.0.0.1:8003/mcp",
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()
                print("\nTESTING GET_MENU TOOL...")

                menu_result = await session.call_tool(
                    "get_menu",
                    arguments={
                        "restaurant_id": "R049"
                    }
                )

                print("\nGET MENU RESULT:")
                print(menu_result)
                print("\nTESTING SEARCH_RESTAURANTS TOOL...")

                search_result = await session.call_tool(
                    "search_restaurants",
                    arguments={
                        "city": "Bengaluru"
                    }
                )

                print("\nSEARCH RESTAURANTS RESULT:")
                print(search_result)
                print("\nTESTING SEARCH_RESTAURANTS TOOL...")

                search_result = await session.call_tool(
                    "search_restaurants",
                    arguments={
                        "city": "Vizianagaram"
                    }
                )

                print("\nSEARCH RESTAURANTS RESULT:")
                print(search_result)

                result = await session.list_tools()

                print("\nAUTHENTICATED MCP CONNECTION SUCCESSFUL!")
                print("\nAVAILABLE TOOLS:")

                for tool in result.tools:
                    print("-", tool.name)

                print("\nTESTING AUTHENTICATED VIEW_CART TOOL...")

                cart_result = await session.call_tool(
                    "view_cart",
                    arguments={}
                )

                print("\nCART RESULT:")
                print(cart_result)

                print("\nTESTING ADD_TO_CART TOOL...")

                add_result = await session.call_tool(
                    "add_to_cart",
                    arguments={
                        "dish_id": "D1201",
                        "quantity": 1
                    }
                )

                print("\nADD TO CART RESULT:")
                print(add_result)
                print("\nVERIFYING UPDATED CART...")

                updated_cart = await session.call_tool(
                    "view_cart",
                    arguments={}
                )

                print("\nUPDATED CART:")
                print(updated_cart)
                print("\nTESTING PREVIEW_ORDER TOOL...")

                preview_result = await session.call_tool(
                    "preview_order",
                    arguments={}
                )

                print("\nORDER PREVIEW RESULT:")
                print(preview_result)
                import json

                preview_data = json.loads(
                    preview_result.content[0].text
                )

                confirmation_id = preview_data["confirmation_id"]

                print("\nTESTING PLACE_ORDER TOOL...")

                place_result = await session.call_tool(
                    "place_order",
                    arguments={
                        "confirmation_id": confirmation_id
                    }
                )

                print("\nPLACE ORDER RESULT:")
                print(place_result)
                print("\nTESTING TRACK_ORDER TOOL...")

                import json

                place_data = json.loads(
                    place_result.content[0].text
                )

                order_id = place_data["order_id"]

                track_result = await session.call_tool(
                    "track_order",
                    arguments={
                        "order_id": order_id
                    }
                )

                print("\nTRACK ORDER RESULT:")
                print(track_result)
                print("\nTESTING CANCEL_ORDER TOOL...")

                cancel_result = await session.call_tool(
                    "cancel_order",
                    arguments={
                        "order_id": order_id
                    }
                )

                print("\nCANCEL ORDER RESULT:")
                print(cancel_result)


if __name__ == "__main__":
    asyncio.run(main())
