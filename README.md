# 🧞 Twiggy Genie – AI Food Ordering Assistant

Twiggy Genie is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage shopping carts, and place food orders through natural-language conversations.

The project combines FastAPI, Google Gemini, an authenticated Model Context Protocol (MCP) server, SQLite, and a web-based frontend.

## ✨ Features

- **Authentication:** User registration, login and JWT authentication.
- **Restaurant Discovery:** Search restaurants by city, cuisine, dish and restaurant name.
- **Menu Exploration:** View dishes, prices, dietary information and allergens.
- **AI Food Assistant:** Natural-language conversations with Genie.
- **Streaming Responses (G1):** Stream Genie responses in real time using Server-Sent Events (SSE).
- **Tool Activity Trace (G1):** Display readable activity updates when Genie searches restaurants, checks menus, updates carts and processes orders.
- **Cart Management:** Add dishes, set quantities, remove items and view carts.
- **Order Preview:** Review items and total before placing an order.
- **Order Confirmation:** Require explicit confirmation before order placement.
- **High-Value Protection:** Separate acknowledgement for orders exceeding ₹2,000.
- **Order Tracking:** Retrieve order status and details.
- **Order Cancellation:** Cancel orders at eligible stages.
- **Dietary Preferences:** Vegetarian, Jain, eggetarian and non-vegetarian preferences.
- **Allergen Protection:** Filter dishes according to saved allergen restrictions.
- **Budget Validation:** Apply user budget restrictions.
- **User Isolation:** Protect carts and orders through authenticated ownership checks.
- **Order Lifecycle:** Simulate order progress from placement to delivery.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API |
| SQLite | Database |
| SQLAlchemy | ORM |
| Pydantic | Data validation |
| JWT | Authentication |
| Google Gemini | AI assistant |
| MCP | AI tool integration |
| Streamable HTTP | MCP communication |
| HTML, CSS, JavaScript | Frontend |

## 📁 Project Structure

```text
twiggy-genie/
├── backend/
│   ├── agent.py
│   ├── auth.py
│   ├── commerce.py
│   ├── database.py
│   ├── main.py
│   ├── mcp_server.py
│   ├── models.py
│   ├── schemas.py
│   └── seed.py
├── data/
│   └── raw/
│       ├── dishes.csv
│       ├── dishes.json
│       ├── intents.json
│       ├── restaurants.csv
│       └── restaurants.json
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── tests/
├── docs/
├── scripts/
├── evaluate.py
├── test_genie_mcp.py
├── requirements.txt
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd twiggy-genie
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure:

```env
GEMINI_API_KEY=your_gemini_api_key
JWT_SECRET_KEY=your_long_random_secret
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit your real `.env` file or credentials.

### 4. Initialize the database

```bash
python -m backend.seed
```

### 5. Start the FastAPI backend

Open Terminal 1:

```bash
uvicorn backend.main:app --reload --port 8002
```

API: http://127.0.0.1:8002

Swagger documentation: http://127.0.0.1:8002/docs

### 6. Start the MCP server

Open Terminal 2:

```bash
python -m backend.mcp_server
```

MCP endpoint: http://127.0.0.1:8003/mcp

The MCP endpoint requires authentication.

### 7. Start the frontend

Open Terminal 3:

```bash
cd frontend
python -m http.server 5500
```

Open http://127.0.0.1:5500 in your browser.

## 🔧 MCP Tools

The MCP server exposes exactly eight registered tools:

1. `search_restaurants` – Search restaurants.
2. `get_menu` – Retrieve a restaurant menu.
3. `add_to_cart` – Add, set or remove cart items using its `action` parameter.
4. `view_cart` – View the authenticated user's cart.
5. `preview_order` – Preview the order and generate a confirmation ID.
6. `place_order` – Record high-value acknowledgement or place an order using its `action` parameter.
7. `track_order` – Track an order.
8. `cancel_order` – Cancel an eligible order.

## 🛡️ Security and Validation

- JWT-based authentication.
- Authenticated MCP requests.
- Password hashing.
- Per-user cart and order isolation.
- Confirmation ID ownership and expiry validation.
- Protection against confirmation reuse.
- Restaurant availability checks.
- Dietary and allergen restrictions.
- Budget validation.
- Separate high-value order acknowledgement.
- Order lifecycle and cancellation validation.
- Protection against untrusted instructions in restaurant data.

## 🧪 Testing and Evaluation

### MCP integration test

```bash
python test_genie_mcp.py
```

### Automated intent evaluation

```bash
python evaluate.py
```

The evaluator uses `data/raw/intents.json` to test natural-language ordering requests and records task outcomes, constraint checks, tool calls and response latency.

### Previously recorded evaluation

An earlier evaluation run recorded:

| Metric | Result |
|---|---:|
| Test cases | 40 |
| Passed | 9 |
| Failed | 31 |
| Errors | 0 |
| Success rate | 22.5% |
| Average latency | 11.09 seconds |
| Total tool calls | 160 |
| Average tool calls | 4.0 |

These results are from an earlier run, before subsequent evaluator and prompt changes. They are not a final evaluation of the latest code.

A later evaluation attempt was blocked because the Gemini API free-tier daily request quota was exhausted. All 40 cases returned API errors, so that run does not represent 40 application test failures.

API cost was not measured.

## 📐 Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture, database design, MCP integration, authentication and order workflow.

## 🚀 Future Improvements

- Online payment integration.
- Live restaurant and delivery integrations.
- Real-time order updates.
- Streaming AI responses and tool traces.
- Voice and multilingual ordering.
- Improved conversation preference memory.

## 👩‍💻 Project Information

**Project:** Twiggy Genie  
**Category:** AI-Powered Food Ordering Assistant  
**Backend:** FastAPI and Python  
**AI:** Google Gemini  
**Tool Integration:** Model Context Protocol (MCP)  
**Database:** SQLite