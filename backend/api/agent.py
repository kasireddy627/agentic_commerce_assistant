import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from langgraph.types import Command

from backend.agents.graph import commerce_graph
from backend.core.security import get_current_user
from backend.schemas.agent import (
    AgentChatRequest,
    AgentStatusResponse,
    RecommendationCard,
    SelectRecommendationRequest,
)

router = APIRouter(tags=["Agentic Shopping"])


def _thread_config(user_id: str, session_id: str) -> dict:
    # Scope LangGraph thread_id strictly to the authenticated user_id
    return {"configurable": {"thread_id": f"{user_id}:{session_id}"}}


def _build_status_response(session_id: str, values: dict) -> AgentStatusResponse:
    recs = [RecommendationCard(**r) for r in values.get("recommendations", [])]
    stage = values.get("stage", "UNKNOWN")
    pending = "PAYMENT_APPROVAL" if stage == "AWAITING_PAYMENT_APPROVAL" else (
        "PRODUCT_SELECTION" if stage == "AWAITING_PRODUCT_SELECTION" else None
    )
    return AgentStatusResponse(
        session_id=session_id,
        stage=stage,
        assistant_message=values.get("assistant_message", ""),
        needs_clarification=bool(values.get("needs_clarification", False)),
        recommendations=recs,
        selected_product_id=values.get("selected_product_id"),
        order_id=values.get("order_id"),
        pending_approval=pending,
    )


@router.post("/agent/chat", response_model=AgentStatusResponse)
def agent_chat(payload: AgentChatRequest, current_user=Depends(get_current_user)):
    session_id = payload.session_id or f"SES-{uuid.uuid4().hex[:10].upper()}"
    config = _thread_config(current_user["user_id"], session_id)

    result = commerce_graph.invoke(
        {
            "user_id": current_user["user_id"],
            "session_id": session_id,
            "user_message": payload.message,
        },
        config=config,
    )
    return _build_status_response(session_id, result)


@router.get("/agent/status/{session_id}", response_model=AgentStatusResponse)
def agent_status(session_id: str, current_user=Depends(get_current_user)):
    config = _thread_config(current_user["user_id"], session_id)
    snapshot = commerce_graph.get_state(config)
    if not snapshot or not snapshot.values:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shopping session not found.",
        )
    return _build_status_response(session_id, snapshot.values)


@router.post("/recommendations/select", response_model=AgentStatusResponse)
def select_recommendation(
    payload: SelectRecommendationRequest,
    current_user=Depends(get_current_user),
):
    config = _thread_config(current_user["user_id"], payload.session_id)
    snapshot = commerce_graph.get_state(config)
    if not snapshot or not snapshot.values:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shopping session not found.",
        )

    recs = snapshot.values.get("recommendations", [])
    valid_ids = {r["product_id"] for r in recs}
    if payload.product_id not in valid_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected product_id is not in the current recommendations.",
        )

    result = commerce_graph.invoke(
        Command(
            resume={
                "product_id": payload.product_id,
                "quantity": payload.quantity,
                "address_id": payload.address_id,
            }
        ),
        config=config,
    )
    return _build_status_response(payload.session_id, result)