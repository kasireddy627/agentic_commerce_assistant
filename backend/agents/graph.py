from typing import Any, Dict, List, Optional, TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from backend.agents.discovery import discover_in_stock_products
from backend.agents.guardrails import check_prompt_safety, validate_intent_constraints
from backend.agents.intent import extract_intent
from backend.agents.ranking import rank_top_products
from backend.schemas.agent import ExtractedIntent
from backend.schemas.order import OrderCreateRequest
from backend.services import order_service, user_service


class CommerceState(TypedDict, total=False):
    user_id: str
    session_id: str
    user_message: str
    intent: Dict[str, Any]
    needs_clarification: bool
    assistant_message: str
    recommendations: List[Dict[str, Any]]
    selected_product_id: Optional[str]
    selected_quantity: int
    selected_address_id: Optional[str]
    order_id: Optional[str]
    stage: str


def intent_node(state: CommerceState) -> CommerceState:
    msg = state["user_message"]
    check_prompt_safety(msg)
    extracted = validate_intent_constraints(extract_intent(msg))
    if extracted.needs_clarification:
        return {
            "intent": extracted.model_dump(),
            "needs_clarification": True,
            "assistant_message": extracted.clarifying_question
            or "Could you share which product category and budget you're looking for?",
            "recommendations": [],
            "stage": "CLARIFICATION_NEEDED",
        }
    return {
        "intent": extracted.model_dump(),
        "needs_clarification": False,
        "stage": "INTENT_EXTRACTED",
    }


def discover_and_rank_node(state: CommerceState) -> CommerceState:
    intent = ExtractedIntent(**state["intent"])
    candidates = discover_in_stock_products(intent)
    if not candidates:
        return {
            "recommendations": [],
            "assistant_message": "No in-stock products matched all of your filters. Try adjusting your budget or specs.",
            "stage": "NO_RESULTS",
        }

    ranked = rank_top_products(candidates, intent, top_k=3)
    return {
        "recommendations": [r.model_dump() for r in ranked],
        "assistant_message": f"I found {len(ranked)} in-stock option(s) matching your request. Select one to review your order.",
        "stage": "AWAITING_PRODUCT_SELECTION",
    }


def product_hitl_node(state: CommerceState) -> CommerceState:
    # HITL Checkpoint 1: pause until user explicitly selects a product
    choice = interrupt(
        {
            "checkpoint": "PRODUCT_SELECTION",
            "recommendations": state.get("recommendations", []),
        }
    )
    return {
        "selected_product_id": choice["product_id"],
        "selected_quantity": int(choice.get("quantity", 1)),
        "selected_address_id": choice.get("address_id"),
        "stage": "PRODUCT_SELECTED",
    }


def prepare_order_node(state: CommerceState) -> CommerceState:
    user_id = state["user_id"]
    address_id = state.get("selected_address_id")

    if not address_id:
        addresses = user_service.list_addresses(user_id)
        if not addresses:
            return {
                "assistant_message": "Please add a delivery address in Profile & Addresses before placing an order.",
                "stage": "ADDRESS_REQUIRED",
            }
        default_addr = next((a for a in addresses if a.is_default), addresses[0])
        address_id = default_addr.address_id

    order = order_service.create_order(
        user_id=user_id,
        payload=OrderCreateRequest(
            product_id=state["selected_product_id"],
            quantity=state.get("selected_quantity", 1),
            address_id=address_id,
        ),
    )
    return {
        "order_id": order.order_id,
        "selected_address_id": address_id,
        "assistant_message": f"Order {order.order_id} is reserved. Please review and approve payment to complete.",
        "stage": "AWAITING_PAYMENT_APPROVAL",
    }


def _route_after_intent(state: CommerceState) -> str:
    if state.get("needs_clarification"):
        return END
    return "discover_and_rank"


def _route_after_rank(state: CommerceState) -> str:
    if not state.get("recommendations"):
        return END
    return "product_hitl"


builder = StateGraph(CommerceState)
builder.add_node("intent", intent_node)
builder.add_node("discover_and_rank", discover_and_rank_node)
builder.add_node("product_hitl", product_hitl_node)
builder.add_node("prepare_order", prepare_order_node)

builder.add_edge(START, "intent")
builder.add_conditional_edges("intent", _route_after_intent)
builder.add_conditional_edges("discover_and_rank", _route_after_rank)
builder.add_edge("product_hitl", "prepare_order")
builder.add_edge("prepare_order", END)

checkpointer = MemorySaver()
commerce_graph = builder.compile(checkpointer=checkpointer)