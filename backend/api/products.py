from typing import List
from fastapi import APIRouter, Depends

from backend.core.security import get_current_user
from backend.schemas.product import BulkInventoryRequest, InventoryStatus, ProductSearchRequest, ProductWithStock
from backend.services.inventory import check_bulk_stock
from backend.services.product_catalog import load_products

router = APIRouter(tags=["Products & Inventory"])


@router.post("/products/search", response_model=List[ProductWithStock])
def search_products(payload: ProductSearchRequest, current_user=Depends(get_current_user)):
    catalog = load_products()
    matches = []
    for p in catalog:
        if payload.category and p.get("category", "").lower() != payload.category.lower():
            continue
        if payload.brand and p.get("brand", "").lower() != payload.brand.lower():
            continue
        if payload.max_price is not None and p.get("price", float("inf")) > payload.max_price:
            continue
        if payload.min_price is not None and p.get("price", 0) < payload.min_price:
            continue

        specs_ok = True
        for k, v in payload.specs.items():
            if p.get("specs", {}).get(k) != v:
                specs_ok = False
                break
        if specs_ok:
            matches.append(p)

    stock_map = check_bulk_stock([m["product_id"] for m in matches])
    results: List[ProductWithStock] = []
    for m in matches:
        st = stock_map.get(m["product_id"])
        results.append(
            ProductWithStock(
                **m,
                available_quantity=st.available_quantity if st else 0,
                reserved_quantity=st.reserved_quantity if st else 0,
            )
        )
    return results


@router.post("/inventory/check-bulk", response_model=List[InventoryStatus])
def bulk_inventory(payload: BulkInventoryRequest, current_user=Depends(get_current_user)):
    stock_map = check_bulk_stock(payload.product_ids)
    return list(stock_map.values())