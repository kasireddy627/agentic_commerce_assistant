import argparse
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "commerce.db"

TABLE_QUERIES = {
    "users": "SELECT user_id, full_name, email, phone, is_active, created_at FROM users ORDER BY created_at DESC",
    "addresses": "SELECT address_id, user_id, label, recipient_name, phone, city, state, postal_code, is_default FROM addresses ORDER BY created_at DESC",
    "inventory": "SELECT product_id, available_quantity, reserved_quantity, updated_at FROM inventory ORDER BY product_id ASC",
    "orders": "SELECT order_id, user_id, product_id, product_name_snapshot, quantity, total_amount, currency, status, summary_version, created_at FROM orders ORDER BY created_at DESC",
    "inventory_reservations": "SELECT reservation_id, order_id, product_id, quantity, status, expires_at FROM inventory_reservations ORDER BY expires_at DESC",
    "payments": "SELECT payment_id, order_id, user_id, amount, status, provider_reference, idempotency_key, created_at FROM payments ORDER BY created_at DESC",
    "approval_events": "SELECT event_id, order_id, user_id, approval_type, summary_version, timestamp FROM approval_events ORDER BY timestamp DESC",
    "audit_logs": "SELECT event_id, actor_user_id, action, entity_type, entity_id, timestamp, details FROM audit_logs ORDER BY timestamp DESC",
}


def _truncate(val: object, max_len: int = 36) -> str:
    text = "" if val is None else str(val)
    return text if len(text) <= max_len else text[: max_len - 3] + "..."


def print_table(name: str, rows: list[sqlite3.Row]) -> None:
    print(f"\n=== {name.upper()} ({len(rows)} row{'s' if len(rows) != 1 else ''}) ===")
    if not rows:
        print("  (empty)")
        return

    headers = list(rows[0].keys())
    str_rows = [[_truncate(row[h]) for h in headers] for row in rows]
    widths = [max(len(h), *(len(r[i]) for r in str_rows)) for i, h in enumerate(headers)]

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)) + " |"

    print(sep)
    print(header_line)
    print(sep)
    for r in str_rows:
        print("| " + " | ".join(r[i].ljust(widths[i]) for i in range(len(headers))) + " |")
    print(sep)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect tables in data/commerce.db")
    parser.add_argument("--table", choices=list(TABLE_QUERIES.keys()), help="Inspect a single table")
    parser.add_argument("--json", action="store_true", help="Output as formatted JSON")
    args = parser.parse_args()

    if not DB_PATH.exists():
        print(f"Database not found at: {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    targets = [args.table] if args.table else list(TABLE_QUERIES.keys())
    output = {}

    for table in targets:
        rows = conn.execute(TABLE_QUERIES[table]).fetchall()
        if args.json:
            output[table] = [dict(r) for r in rows]
        else:
            print_table(table, rows)

    if args.json:
        print(json.dumps(output, indent=2))

    conn.close()


if __name__ == "__main__":
    main()