from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExtractedIntent(BaseModel):
    category: Optional[str] = Field(default=None, description="Product category e.g. laptop, smartphone, headphones")
    max_price: Optional[float] = Field(default=None, description="Maximum budget in INR")
    min_price: Optional[float] = Field(default=None, description="Minimum budget in INR")
    brand: Optional[str] = Field(default=None, description="Requested brand name")
    specs: Dict[str, Any] = Field(default_factory=dict, description="Exact hardware/product specs requested")
    soft_preferences: List[str] = Field(default_factory=list, description="Soft preferences like battery life, lightweight")
    needs_clarification: bool = Field(default=False, description="True if request lacks a product category or clear intent")
    clarifying_question: Optional[str] = Field(default=None, description="Concise question to ask the user")


class AgentChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=1000)


class RecommendationCard(BaseModel):
    product_id: str
    name: str
    category: str
    brand: str
    price: float
    currency: str
    description: str
    specs: Dict[str, Any]
    rating: float
    review_count: int
    review_summary: str
    available_quantity: int
    score: float
    score_breakdown: Dict[str, float]
    explanation: str


class AgentStatusResponse(BaseModel):
    session_id: str
    stage: str
    assistant_message: str
    needs_clarification: bool = False
    recommendations: List[RecommendationCard] = Field(default_factory=list)
    selected_product_id: Optional[str] = None
    order_id: Optional[str] = None
    pending_approval: Optional[str] = None


class SelectRecommendationRequest(BaseModel):
    session_id: str
    product_id: str
    quantity: int = Field(default=1, ge=1, le=10)
    address_id: Optional[str] = None