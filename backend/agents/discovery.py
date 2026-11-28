from typing import Any, Dict, List
from backend.schemas.agent import ExtractedIntent
from backend.services.inventory import check_bulk_stock
from backend.services.product_catalog import load_products


def discover_in_stock_products(intent: ExtractedIntent) -> List[Dict[str, Any]]:
    catalog = load_products()
    matches: List[Dict[str, Any]] = []

    for p in catalog:
        if intent.category and p.get("category", "").lower() != intent.category.lower():
            continue
        if intent.brand and p.get("brand", "").lower() != intent.brand.lower():
            continue
        if intent.max_price is not None and p.get("price", float("inf")) > intent.max_price:
            continue
        if intent.min_price is not None and p.get("price", 0) < intent.min_price:
            continue

        specs_match = True
        product_specs = p.get("specs", {})
        for key, expected in intent.specs.items():
            actual = product_specs.get(key)
            if isinstance(expected, str) and isinstance(actual, str):
                if expected.lower() not in actual.lower():
                    specs_match = False
                    break
            elif actual != expected:
                specs_match = False
                break

        if specs_match:
            matches.append(p)

    if not matches:
        return []

    stock_map = check_bulk_stock([m["product_id"] for m in matches])
    in_stock: List[Dict[str, Any]] = []
    for m in matches:
        st = stock_map.get(m["product_id"])
        if st and st.available_quantity > 0:
            item = dict(m)
            item["available_quantity"] = st.available_quantity
            in_stock.append(item)

    return in_stock