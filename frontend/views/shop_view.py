import uuid
import streamlit as st
from frontend.api_client import APIClient, APIError


def render_shop_view(client: APIClient) -> None:
    st.header("Shop Assistant")

    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = [
            {
                "role": "assistant",
                "content": "Hi! Tell me what you're looking for (e.g., *Find a laptop under 60,000 with 16GB RAM and 512GB SSD*).",
            }
        ]
    if "agent_session_id" not in st.session_state:
        st.session_state["agent_session_id"] = None
    if "recommendations" not in st.session_state:
        st.session_state["recommendations"] = []
    if "active_order_id" not in st.session_state:
        st.session_state["active_order_id"] = None

    # Render conversation history
    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input
    user_prompt = st.chat_input("Describe the product, specs, or budget you want...")
    if user_prompt:
        st.session_state["chat_messages"].append({"role": "user", "content": user_prompt})
        st.session_state["active_order_id"] = None

        try:
            res = client.agent_chat(
                message=user_prompt,
                session_id=st.session_state["agent_session_id"],
            )
            st.session_state["agent_session_id"] = res["session_id"]
            st.session_state["recommendations"] = res.get("recommendations", [])
            st.session_state["chat_messages"].append(
                {"role": "assistant", "content": res["assistant_message"]}
            )
            st.rerun()
        except APIError as e:
            st.session_state["chat_messages"].append({"role": "assistant", "content": f"Error: {e}"})
            st.rerun()

    # HITL Checkpoint 1: 3-column recommendation cards
    recs = st.session_state.get("recommendations", [])
    if recs and not st.session_state.get("active_order_id"):
        st.subheader("Top Recommendations")
        try:
            addresses = st.session_state.get("addresses", [])
        except APIError:
            addresses = []

        if not addresses:
            st.warning("Please add a delivery address in **Profile & Addresses** before selecting a product.")
        else:
            default_idx = next((i for i, a in enumerate(addresses) if a.get("is_default")), 0)
            selected_addr = st.selectbox(
                "Delivery Address",
                options=addresses,
                index=default_idx,
                format_func=lambda a: f"{a['label']} — {a['line1']}, {a['city']} ({a['postal_code']})",
            )
            qty = st.number_input("Quantity", min_value=1, max_value=10, value=1, step=1)

            cols = st.columns(len(recs))
            for idx, rec in enumerate(recs):
                with cols[idx]:
                    with st.container(border=True):
                        st.markdown(f"### {rec['name']}")
                        st.caption(f"{rec['brand']} • Score: **{rec['score']}/100**")
                        st.markdown(f"**{rec['currency']} {int(rec['price']):,}**")
                        st.success(f"In stock: {rec['available_quantity']} unit(s)")
                        st.write(rec["description"])

                        with st.expander("Specs & Score Breakdown"):
                            st.json(rec["specs"])
                            st.json(rec["score_breakdown"])

                        if st.button("Select Product", key=f"select_{rec['product_id']}", type="primary"):
                            try:
                                sel = client.select_recommendation(
                                    session_id=st.session_state["agent_session_id"],
                                    product_id=rec["product_id"],
                                    quantity=int(qty),
                                    address_id=selected_addr["address_id"],
                                )
                                st.session_state["active_order_id"] = sel["order_id"]
                                st.session_state["chat_messages"].append(
                                    {"role": "assistant", "content": sel["assistant_message"]}
                                )
                                st.rerun()
                            except APIError as e:
                                st.error(str(e))

    # HITL Checkpoint 2: Inline Checkout & Payment Approval Card
    order_id = st.session_state.get("active_order_id")
    if order_id:
        try:
            order = client.get_order_detail(order_id)
        except APIError as e:
            st.error(str(e))
            return

        if order["status"] == "RESERVED":
            st.subheader("Checkout & Payment Approval")
            with st.container(border=True):
                snap = order["shipping_snapshot"]
                st.markdown(f"**Order ID:** `{order['order_id']}` (Summary v{order['summary_version']})")
                st.markdown(f"**Product:** {order['product_name_snapshot']} × {order['quantity']}")
                st.markdown(f"**Total Payable:** `{order['currency']} {int(order['total_amount']):,}`")
                st.markdown(
                    f"**Deliver To:** {snap['recipient_name']} ({snap['label']}) — "
                    f"{snap['line1']}, {snap['city']}, {snap['state']} {snap['postal_code']}"
                )

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Approve & Pay", type="primary"):
                        try:
                            client.approve_payment(
                                order_id=order["order_id"],
                                total_amount=order["total_amount"],
                                summary_version=order["summary_version"],
                            )
                            pay = client.process_payment(
                                order_id=order["order_id"],
                                idempotency_key=f"ui_{order['order_id']}_{uuid.uuid4().hex[:8]}",
                            )
                            st.session_state["chat_messages"].append(
                                {
                                    "role": "assistant",
                                    "content": f"Payment succeeded (`{pay['payment_id']}`)! Order `{order['order_id']}` is now **PAID**.",
                                }
                            )
                            st.session_state["active_order_id"] = None
                            st.session_state["recommendations"] = []
                            st.rerun()
                        except APIError as e:
                            st.error(str(e))
                with col2:
                    if st.button("Cancel Order"):
                        try:
                            client.cancel_order(order["order_id"])
                            st.session_state["active_order_id"] = None
                            st.info(f"Order {order['order_id']} cancelled and stock released.")
                            st.rerun()
                        except APIError as e:
                            st.error(str(e))