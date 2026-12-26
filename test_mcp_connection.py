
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
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()
        token = response.json()["token"]

    print("Token generated successfully!")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx2.AsyncClient(
        headers=headers
    ) as http_client:

        print("Connecting to MCP server...")

        async with streamable_http_client(
            "http://127.0.0.1:8003/mcp",
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("\nConnected successfully!")

                tools = await session.list_tools()

                print("\nAvailable MCP tools:")

                for tool in tools.tools:
                    print("\n------------------------------")
                    print("Tool name:", tool.name)
                    print("Description:", tool.description)
                    print("Complete tool information:")
                    print(tool.model_dump())
                    print("Available attributes:")
                    print(dir(tool))
                print("\nTotal tools:", len(tools.tools))


if __name__ == "__main__":
    asyncio.run(main())
