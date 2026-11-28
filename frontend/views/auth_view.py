import streamlit as st
from frontend.api_client import APIClient, APIError


def render_auth_view() -> None:
    st.title("Agentic Commerce Assistant")
    st.caption("Sign in or create an account to start shopping with AI-assisted recommendations.")

    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", type="primary")

        if submitted:
            try:
                data = APIClient().login(email=email, password=password)
                st.session_state["auth_token"] = data["access_token"]
                st.session_state["user_info"] = {
                    "user_id": data["user_id"],
                    "full_name": data["full_name"],
                    "email": data["email"],
                }
                st.rerun()
            except APIError as e:
                st.error(str(e))

    with register_tab:
        with st.form("register_form"):
            full_name = st.text_input("Full Name")
            email = st.text_input("Email Address")
            phone = st.text_input("Phone Number (optional, e.g. +919182052360)")
            password = st.text_input("Password (min 8 characters)", type="password")
            submitted = st.form_submit_button("Create Account", type="primary")

        if submitted:
            try:
                data = APIClient().register(
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    password=password,
                )
                st.session_state["auth_token"] = data["access_token"]
                st.session_state["user_info"] = {
                    "user_id": data["user_id"],
                    "full_name": data["full_name"],
                    "email": data["email"],
                }
                st.success("Account created!")
                st.rerun()
            except APIError as e:
                st.error(str(e))