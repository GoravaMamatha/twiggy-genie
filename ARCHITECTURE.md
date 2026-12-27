# Twiggy Genie – System Architecture

## 1. Project Overview

Twiggy Genie is an AI-powered food ordering assistant built using FastAPI, SQLite, the Model Context Protocol (MCP), and Google's Gemini API.

The application allows authenticated users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders, track deliveries, and cancel eligible orders through a natural-language chat interface.

## 2. System Architecture

```text
                       USER
                         |
                         v
                FRONTEND (HTML/CSS/JS)
                         |
                         v
                  FASTAPI BACKEND
                    /         \
                   /           \
                  v             v
          REST API ENDPOINTS   GENIE AI AGENT
                                   |
                                   v
                              GOOGLE GEMINI
                                   |
                                   v
                               MCP CLIENT
                                   |
                         Authenticated HTTP
                         Streamable HTTP
                                   |
                                   v
                           REMOTE MCP SERVER
                               (/mcp)
                                   |
                                   v
                           EIGHT MCP TOOLS
                                   |
                                   v
                            COMMERCE LOGIC
                                   |
                                   v
                           SQLITE DATABASE
```

The FastAPI backend handles authentication, REST API requests and application services. The Genie agent uses Google Gemini to understand natural-language requests and invokes the authenticated remote MCP server for commerce operations.

### Streaming Chat and Tool Activity Trace (G1)

The frontend communicates with the FastAPI streaming endpoint `/api/chat/stream` using Server-Sent Events (SSE). The Genie agent streams tool activity events while executing MCP tools. Each event identifies the tool and its execution status (`running`, `completed`, or `error`). After tool execution finishes, the backend streams the final assistant reply to the frontend. This provides users with visibility into Genie’s operations while a request is being processed.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend API | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT |
| AI Model | Google Gemini API |
| AI Tool Integration | Model Context Protocol |
| MCP Transport | Streamable HTTP |
| Evaluation | Python, JSON, HTTPX |

## 4. Backend Structure

The `backend/` directory contains the main application modules.

- `main.py` – FastAPI application and REST API endpoints.
- `agent.py` – Gemini-powered conversational agent and MCP client integration.
- `mcp_server.py` – Authenticated MCP server exposing eight commerce tools.
- `commerce.py` – Restaurant, menu, cart, order and order lifecycle business logic.
- `auth.py` – User authentication, password handling and JWT token operations.
- `database.py` – SQLAlchemy database connection and session management.
- `models.py` – Database table definitions.
- `schemas.py` – Request and response validation schemas.
- `seed.py` – Loading restaurant and dish data into the database.

## 5. Database Design

The application uses SQLite with SQLAlchemy ORM.

It contains nine main tables:

| Table | Purpose |
|---|---|
| restaurants | Restaurant information, location, cuisine, ratings and availability |
| dishes | Menu items, prices, dietary types and allergens |
| users | User accounts, saved delivery city, diet, allergens and budget |
| carts | User-specific shopping carts |
| cart_items | Dishes and quantities in each cart |
| orders | Order totals, ownership, status and creation time |
| order_items | Items and prices recorded in placed orders |
| order_confirmations | Preview confirmation IDs, cart snapshots and expiry |
| high_value_confirmations | Separate acknowledgements for high-value orders |

### Important relationships

- One restaurant can have multiple dishes.
- Each dish belongs to a restaurant.
- Each cart belongs to a user.
- Cart items reference carts and dishes.
- Orders belong to users.
- Order items reference orders and dishes.
- Order and high-value confirmations are associated with users.

## 6. Authentication and User Isolation

- Users authenticate using JWT access tokens.
- Protected API and MCP operations identify the authenticated user.
- Cart and order operations enforce ownership checks.
- One user cannot access another user's cart or orders.
- Passwords are stored as hashes rather than plain text.
- The evaluation token endpoint creates separate evaluation users.

## 7. MCP Server

The remote MCP server exposes exactly eight registered tools:

1. `search_restaurants` – Search restaurants by city, cuisine, dish or restaurant name.
2. `get_menu` – Retrieve a restaurant's menu.
3. `add_to_cart` – Add, set or remove cart items using an action parameter.
4. `view_cart` – View the authenticated user's cart.
5. `preview_order` – Calculate the order total and generate a confirmation ID.
6. `place_order` – Record high-value acknowledgement or place an order using an action parameter.
7. `track_order` – Retrieve order status and details.
8. `cancel_order` – Cancel an eligible order.

The MCP server uses authenticated Streamable HTTP communication.

## 8. Order Processing Workflow

1. The user searches for restaurants.
2. The user selects a restaurant and views its menu.
3. The user adds or modifies cart items.
4. The system checks restaurant availability and applicable dietary and allergen restrictions.
5. The user requests an order preview.
6. The backend calculates the total and creates a user-specific confirmation ID with an expiry.
7. For orders exceeding ₹2,000, the user must acknowledge the high-value warning separately.
8. The user must then provide normal order confirmation.
9. The backend validates the confirmation, ownership, expiry, cart snapshot and order restrictions.
10. The order is created and the cart is cleared.
11. The user can track or cancel an eligible order.

## 9. Safety and Validation

The application includes safeguards for:

- Vegetarian, non-vegetarian, egg and Jain dietary preferences.
- Allergen restrictions.
- User budget limits.
- Restaurant opening status.
- Confirmation ID ownership and expiry.
- Reuse of confirmation IDs.
- Separate high-value order acknowledgement.
- Cross-user cart and order access.
- Order lifecycle and cancellation rules.
- Untrusted instructions embedded in restaurant data.

## 10. Evaluation

The project includes `evaluate.py` and `data/raw/intents.json` for automated testing of natural-language food-ordering requests.

The evaluator records:

- Task success and failures.
- Constraint violations.
- MCP tool calls.
- Average response latency.
- API cost information when available.

Evaluation results and API quota limitations are documented separately in the project README.

## 11. Future Improvements

- Real-time order status updates.
- Streaming AI responses and tool traces.
- Improved preference memory.
- Voice ordering and multilingual support.
- Live restaurant and delivery integrations.