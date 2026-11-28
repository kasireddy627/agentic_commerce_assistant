import streamlit as st
from frontend.api_client import APIClient, APIError


def render_orders_view(client: APIClient) -> None:
    st.header("My Orders")

    try:
        orders = client.list_orders()
    except APIError as e:
        st.error(str(e))
        return

    if not orders:
        st.info("You haven't placed any orders yet.")
        return

    for order in orders:
        label = (
            f"{order['order_id']}  |  {order['product_name_snapshot']} (×{order['quantity']})  |  "
            f"{order['currency']} {int(order['total_amount']):,}  |  Status: {order['status']}"
        )
        with st.expander(label):
            try:
                detail = client.get_order_detail(order["order_id"])
            except APIError as e:
                st.error(str(e))
                continue

            snap = detail["shipping_snapshot"]
            st.markdown(f"**Created:** {detail['created_at']}")
            st.markdown(f"**Unit Price:** {detail['currency']} {int(detail['unit_price']):,}")
            st.markdown(
                f"**Shipping Address:** {snap['recipient_name']} ({snap['label']}), "
                f"{snap['line1']}, {snap['city']}, {snap['state']} {snap['postal_code']}"
            )

            if detail.get("payment"):
                pay = detail["payment"]
                st.markdown(
                    f"**Payment:** `{pay['payment_id']}` ({pay['status']}) — Ref: `{pay['provider_reference']}`"
                )

            if detail.get("approval_events"):
                st.markdown("**Human Approval Timeline:**")
                for ev in detail["approval_events"]:
                    st.caption(f"• {ev['approval_type']} (v{ev['summary_version']}) at {ev['timestamp']}")

            if detail["status"] in ("PENDING_APPROVAL", "RESERVED"):
                if st.button("Cancel Order", key=f"cancel_{detail['order_id']}"):
                    try:
                        client.cancel_order(detail["order_id"])
                        st.success(f"Order {detail['order_id']} cancelled and stock released.")
                        st.rerun()
                    except APIError as e:
                        st.error(str(e))