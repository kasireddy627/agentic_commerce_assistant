import uuid
import streamlit as st
from frontend.api_client import APIClient, APIError


def render_store_view(client: APIClient) -> None:
    st.header("Store Catalog")

    col_f1, col_f2, col_f3 = st.columns([2, 2, 3])
    with col_f1:
        category = st.selectbox(
            "Category",
            [
                "All",
                "laptop",
                "smartphone",
                "headphones",
                "electronics_gadgets",
                "household_appliances",
                "mens_clothing",
                "womens_clothing",
                "kids_clothing",
            ],
        )
    with col_f2:
        max_price = st.number_input("Max Price (INR, 0 = Any)", min_value=0, value=0, step=5000)
    with col_f3:
        search_text = st.text_input("Search by name or brand", placeholder="e.g. AeroBook, PixelWave")

    try:
        products = client.search_products(
            category=category,
            max_price=float(max_price) if max_price > 0 else None,
        )
    except APIError as e:
        st.error(str(e))
        return

    if search_text.strip():
        q = search_text.strip().lower()
        products = [
            p for p in products
            if q in p["name"].lower() or q in p["brand"].lower() or q in p["description"].lower()
        ]

    if not products:
        st.info("No products match your filters.")
        return

    # Load saved addresses for direct checkout
    try:
        addresses = st.session_state.get("addresses", [])
    except APIError:
        addresses = []

    selected_addr = None
    if addresses:
        default_idx = next((i for i, a in enumerate(addresses) if a.get("is_default")), 0)
        selected_addr = st.selectbox(
            "Deliver To",
            options=addresses,
            index=default_idx,
            format_func=lambda a: f"{a['label']} — {a['line1']}, {a['city']} ({a['postal_code']})",
        )
    else:
        st.warning("Add a delivery address in **Profile & Addresses** to buy directly from the store.")

    # Inline Payment Approval card if an order was just created from Store
    store_order_id = st.session_state.get("store_active_order_id")
    if store_order_id:
        try:
            order = client.get_order_detail(store_order_id)
            if order["status"] == "RESERVED":
                with st.container(border=True):
                    st.subheader(f"Confirm & Pay — {order['order_id']}")
                    st.markdown(f"**Item:** {order['product_name_snapshot']} × {order['quantity']}")
                    st.markdown(f"**Total:** `{order['currency']} {int(order['total_amount']):,}`")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Approve & Pay", key="store_pay_btn", type="primary"):
                            client.approve_payment(order["order_id"], order["total_amount"], order["summary_version"])
                            pay = client.process_payment(order["order_id"], f"store_{order['order_id']}_{uuid.uuid4().hex[:8]}")
                            st.session_state["store_active_order_id"] = None
                            st.success(f"Payment succeeded (`{pay['payment_id']}`)! View it in **My Orders**.")
                            st.rerun()
                    with c2:
                        if st.button("Cancel Order", key="store_cancel_btn"):
                            client.cancel_order(order["order_id"])
                            st.session_state["store_active_order_id"] = None
                            st.info("Order cancelled and stock released.")
                            st.rerun()
        except APIError as e:
            st.error(str(e))

    # 3-column product grid
    for i in range(0, len(products), 3):
        cols = st.columns(3)
        for col, item in zip(cols, products[i : i + 3]):
            with col:
                with st.container(border=True):
                    st.markdown(f"### {item['name']}")
                    st.caption(f"{item['brand']} • ⭐ {item['rating']} ({item['review_count']} reviews)")
                    st.markdown(f"**{item['currency']} {int(item['price']):,}**")

                    if item["available_quantity"] > 0:
                        st.success(f"In stock: {item['available_quantity']}")
                    else:
                        st.error("Out of stock")

                    st.write(item["description"])
                    with st.expander("Specifications"):
                        st.json(item["specs"])

                    disabled = item["available_quantity"] <= 0 or selected_addr is None
                    if st.button("Buy Now", key=f"buy_{item['product_id']}", type="primary", disabled=disabled):
                        try:
                            order = client._request(
                                "POST",
                                "/orders",
                                json={
                                    "product_id": item["product_id"],
                                    "quantity": 1,
                                    "address_id": selected_addr["address_id"],
                                },
                            )
                            st.session_state["store_active_order_id"] = order["order_id"]
                            st.rerun()
                        except APIError as e:
                            st.error(str(e))