import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from backend.core.config import settings
from backend.core.database import db_session, init_db

REQUIRED_FIELDS = {"product_id", "name", "category", "brand", "price", "currency", "specs"}


def load_products() -> List[Dict[str, Any]]:
    with open(settings.PRODUCTS_CATALOG_PATH, "r", encoding="utf-8") as f:
        products = json.load(f)

    if not isinstance(products, list):
        raise ValueError("products.json must contain a JSON array of products.")

    for item in products:
        missing = REQUIRED_FIELDS - set(item.keys())
        if missing:
            raise ValueError(f"Product {item.get('product_id', '?')} missing fields: {missing}")
        if item["price"] <= 0:
            raise ValueError(f"Product {item['product_id']} must have a positive price.")

    return products


def get_product_by_id(product_id: str) -> Optional[Dict[str, Any]]:
    for product in load_products():
        if product["product_id"] == product_id:
            return product
    return None


def seed_inventory(default_stock: int = 10) -> int:
    """Insert initial inventory rows for any catalog product not yet in SQLite3."""
    products = load_products()
    now = datetime.now(timezone.utc).isoformat()
    inserted = 0

    with db_session() as conn:
        for idx, product in enumerate(products):
            # Make one item low-stock (2 units) to easily test stock/reservation edge cases later
            qty = 2 if idx == 2 else default_stock
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO inventory (product_id, available_quantity, reserved_quantity, updated_at)
                VALUES (?, ?, 0, ?)
                """,
                (product["product_id"], qty, now),
            )
            inserted += cursor.rowcount

    return inserted


if __name__ == "__main__":
    init_db()
    added = seed_inventory()
    catalog = load_products()
    print(f"Database initialized at: {settings.DATABASE_PATH}")
    print(f"Loaded {len(catalog)} products from {settings.PRODUCTS_CATALOG_PATH}")
    print(f"Seeded {added} new inventory rows.")