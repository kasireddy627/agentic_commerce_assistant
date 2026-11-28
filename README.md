# Agentic Commerce Assistant (v2.0)

An end-to-end conversational shopping platform built with **Streamlit**, **FastAPI**, **LangGraph**, **Gemini**, **JSON**, and **SQLite3**. Registered users can browse the live store catalog, shop through a natural-language AI assistant, manage multiple delivery addresses, and complete purchases protected by dual **Human-in-the-Loop (HITL)** approval gates and atomic SQLite3 inventory locking.

---

## Key Features

- **4-View Streamlit Frontend (`frontend/`)**
  - **Store**: Browse `products.json` with category/price/keyword filters, live SQLite3 stock badges, and direct **Buy Now** checkout.
  - **Shop Assistant**: Conversational shopping canvas powered by Gemini + LangGraph, returning up to 3 ranked recommendations with transparent score breakdowns.
  - **My Orders**: Paginated order history with expandable receipts (product snapshot, shipping address snapshot, payment reference, approval timeline) and self-service cancellation.
  - **Profile & Addresses**: Update personal details, change password, and manage multiple labeled delivery addresses with default address selection.
- **Dual Human-in-the-Loop (HITL) Governance**
  - **Checkpoint 1 (Product Selection)**: LangGraph pauses via `interrupt(...)` until the user explicitly selects a recommended product.
  - **Checkpoint 2 (Payment Approval)**: Payment execution requires explicit user authorization cryptographically/version-bound to `order_id`, `total_amount`, and `summary_version`.
- **Deterministic Business Logic & Guardrails**
  - Prompt-injection and approval-bypass detection before LLM calls.
  - Strict cross-user data isolation (`WHERE user_id = ?`) and Bcrypt password hashing + JWT Bearer authentication.
  - Atomic SQLite3 stock reservations (`WHERE available_quantity >= ?`) with automatic stock release on cancellation or failed payment.
  - Idempotency-key enforcement on payments and full `audit_logs` traceability.

---

## Architecture & Agent Workflow

```text
Streamlit UI (Store | Shop Assistant | My Orders | Profile & Addresses)
   │
   ▼  Bearer JWT over REST
FastAPI Backend (/auth, /users, /products, /agent, /orders, /payments)
   │
   ├──► LangGraph Orchestrator (MemorySaver Checkpointer)
   │      ├── 1. intent_node          ──► Guardrails + Gemini (gemini-3.5-flash-lite)
   │      ├── 2. discover_and_rank    ──► Filter products.json + SQLite3 bulk stock + Weighted Ranker
   │      ├── 3. product_hitl         ──► [HITL Checkpoint 1] Pause for explicit product selection
   │      └── 4. prepare_order        ──► Attach saved address + Atomic SQLite3 stock reservation
   │
   └──► Payment Service               ──► [HITL Checkpoint 2] Approval Binding + Idempotent Payment
```

### Weighted Ranking Formula
Eligible in-stock candidates are scored deterministically out of 100:
- **Spec Match**: 40%
- **Price Fit**: 25%
- **Rating**: 15%
- **Review Volume**: 10%
- **Stock Availability**: 10%

---

## Project Structure

```text
agentic-commerce/
├── frontend/
│   ├── app.py                  # Streamlit entrypoint, auth gate & sidebar navigation
│   ├── api_client.py           # Typed HTTP wrapper for FastAPI endpoints
│   └── views/
│       ├── auth_view.py        # Login & registration tabs
│       ├── store_view.py       # Storefront catalog & direct Buy Now checkout
│       ├── shop_view.py        # Conversational Shop Assistant & HITL cards
│       ├── orders_view.py      # Order history, receipts & cancellations
│       └── profile_view.py     # Profile settings, password change & address book
├── backend/
│   ├── main.py                 # FastAPI app initialization & router registration
│   ├── api/                    # REST routers (auth, users, products, agent, orders, payments)
│   ├── agents/                 # LangGraph workflow, intent extractor, discovery, ranking, guardrails
│   ├── services/               # Business logic (auth, user, catalog, inventory, orders, payments)
│   ├── schemas/                # Pydantic v2 request/response models
│   └── core/                   # Config, SQLite3 schema & security/audit utilities
├── data/
│   ├── products.json           # Product catalog specifications
│   └── commerce.db             # SQLite3 database (8 tables)
├── tests/
│   ├── test_auth.py            # Validation, password change & cross-user isolation
│   ├── test_inventory.py       # Concurrent last-unit reservations & approval binding
│   ├── test_orders.py          # End-to-end order, payment & cancellation lifecycle
│   └── test_agent.py           # Guardrails, LangGraph discovery/ranking & HITL resume
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup & Installation

### 1. Create a virtual environment & install dependencies
```bash
python -m venv aca_v
# Windows:
aca_v\Scripts\activate
# macOS / Linux:
source aca_v/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Update `.env` with your keys:
```env
JWT_SECRET_KEY=replace-with-a-strong-secret-key-at-least-32-chars
GEMINI_API_KEY=your-google-ai-studio-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 3. Initialize the SQLite3 database & seed inventory
```bash
python -m backend.services.product_catalog
```
This creates `data/commerce.db` with all 8 tables (`users`, `addresses`, `inventory`, `orders`, `inventory_reservations`, `payments`, `approval_events`, `audit_logs`) and seeds stock from `data/products.json`.

---

## Running the Application

Open two terminals in the project root:

**Terminal 1 — FastAPI Backend**
```bash
uvicorn backend.main:app --reload
```
API docs available at `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)`.

**Terminal 2 — Streamlit Frontend**
```bash
streamlit run frontend/app.py
```
App opens at `http://localhost:8501`.

---

## API Overview

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/auth/register`, `/auth/login` | Account registration & JWT login |
| `GET`, `PATCH` | `/users/me` | View or update profile |
| `POST` | `/users/me/password` | Change password |
| `GET`, `POST`, `PATCH`, `DELETE` | `/users/me/addresses` | Multi-address book & default toggle |
| `GET` | `/users/me/orders` | Paginated user order history |
| `POST` | `/products/search`, `/inventory/check-bulk` | Catalog search & SQLite3 stock lookup |
| `POST` | `/agent/chat` | Conversational shopping & ranking |
| `GET` | `/agent/status/{session_id}` | Current LangGraph state & recommendations |
| `POST` | `/recommendations/select` | Resume HITL Checkpoint 1 & reserve stock |
| `POST`, `GET` | `/orders/preview`, `/orders`, `/orders/{id}`, `/orders/{id}/cancel` | Order lifecycle & cancellation |
| `POST` | `/payments/{id}/approval`, `/payments/{id}/process`, `/payments/webhook` | HITL Checkpoint 2, idempotent payment & webhooks |

---

## Running Tests

Run the full automated test suite (uses isolated temporary SQLite databases):
```bash
pytest -v
```