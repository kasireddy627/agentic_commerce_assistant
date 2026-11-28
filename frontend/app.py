import sys
from pathlib import Path

import streamlit as st

# =========================================================
# PROJECT PATH CONFIGURATION
# =========================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


# =========================================================
# FRONTEND IMPORTS
# =========================================================

from frontend.api_client import APIClient, APIError
from frontend.views.auth_view import render_auth_view
from frontend.views.orders_view import render_orders_view
from frontend.views.profile_view import render_profile_view
from frontend.views.shop_view import render_shop_view
from frontend.views.store_view import render_store_view


# =========================================================
# STREAMLIT CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Agentic Commerce Assistant",
    page_icon="🛒",
    layout="wide",
)


# =========================================================
# AUTHENTICATION
# =========================================================

auth_token = st.session_state.get("auth_token")

if not auth_token:
    render_auth_view()
    st.stop()


# =========================================================
# API CLIENT & USER INFORMATION
# =========================================================

client = APIClient(token=auth_token)

user_info = st.session_state.get("user_info", {})


# =========================================================
# ADDRESS LOADING
# =========================================================

if "addresses" not in st.session_state:
    try:
        st.session_state["addresses"] = client.list_addresses()
    except APIError:
        st.session_state["addresses"] = []

addresses = st.session_state["addresses"]

default_address = next(
    (
        address
        for address in addresses
        if address.get("is_default")
    ),
    addresses[0] if addresses else None,
)

default_city = (
    default_address.get("city", "Not set")
    if default_address
    else "Not set"
)


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown(
        f"### {user_info.get('full_name', 'Shopper')}"
    )

    st.caption(f"Delivering to: **{default_city}**")

    view = st.radio(
        "Navigation",
        options=[
            "Store",
            "Shop Assistant",
            "My Orders",
            "Profile & Addresses",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    if st.button("Sign Out", use_container_width=True):
        st.session_state.clear()
        st.rerun()


# =========================================================
# VIEW ROUTING
# =========================================================

if view == "Store":
    render_store_view(client)

elif view == "Shop Assistant":
    render_shop_view(client)

elif view == "My Orders":
    render_orders_view(client)

elif view == "Profile & Addresses":
    render_profile_view(client)