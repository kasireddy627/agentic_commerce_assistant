from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ProductSearchRequest(BaseModel):
    category: Optional[str] = None
    max_price: Optional[float] = Field(default=None, gt=0)
    min_price: Optional[float] = Field(default=None, gt=0)
    brand: Optional[str] = None
    specs: Dict[str, Any] = Field(default_factory=dict)


class BulkInventoryRequest(BaseModel):
    product_ids: List[str] = Field(..., min_length=1)


class InventoryStatus(BaseModel):
    product_id: str
    available_quantity: int
    reserved_quantity: int
    in_stock: bool


class ProductWithStock(BaseModel):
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
    reserved_quantity: int