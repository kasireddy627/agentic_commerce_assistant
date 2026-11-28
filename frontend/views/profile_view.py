import streamlit as st
from frontend.api_client import APIClient, APIError


def render_profile_view(client: APIClient) -> None:
    st.header("Profile & Addresses")

    profile_tab, addresses_tab = st.tabs(["Personal Information", "Saved Delivery Addresses"])

    with profile_tab:
        try:
            profile = client.get_profile()
        except APIError as e:
            st.error(str(e))
            return

        st.caption(f"Account ID: `{profile['user_id']}` • Member since: {profile['created_at'][:10]}")

        with st.form("update_profile_form"):
            full_name = st.text_input("Full Name", value=profile["full_name"])
            email = st.text_input("Email", value=profile["email"])
            phone = st.text_input("Phone", value=profile.get("phone") or "")
            save_profile = st.form_submit_button("Save Profile", type="primary")

        if save_profile:
            try:
                updated = client.update_profile(full_name=full_name, email=email, phone=phone)
                st.session_state["user_info"]["full_name"] = updated["full_name"]
                st.session_state["user_info"]["email"] = updated["email"]
                st.success("Profile updated.")
                st.rerun()
            except APIError as e:
                st.error(str(e))

        st.subheader("Change Password")
        with st.form("change_password_form"):
            current_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password (min 8 chars)", type="password")
            save_pw = st.form_submit_button("Update Password")

        if save_pw:
            try:
                client.change_password(current_pw, new_pw)
                st.success("Password updated successfully.")
            except APIError as e:
                st.error(str(e))

    with addresses_tab:
        try:
            addresses = client.list_addresses()
        except APIError as e:
            st.error(str(e))
            addresses = []

        if addresses:
            for addr in addresses:
                badge = " (Default)" if addr["is_default"] else ""
                with st.container(border=True):
                    st.markdown(f"**{addr['label']}{badge}** — {addr['recipient_name']} ({addr['phone']})")
                    st.write(
                        f"{addr['line1']}, {addr.get('line2') or ''} {addr['city']}, "
                        f"{addr['state']} {addr['postal_code']}, {addr['country']}"
                    )
                    c1, c2 = st.columns(2)
                    with c1:
                        if not addr["is_default"]:
                            if st.button("Set as Default", key=f"def_{addr['address_id']}"):
                                client.set_default_address(addr["address_id"])
                                st.rerun()
                    with c2:
                        if st.button("Delete", key=f"del_{addr['address_id']}"):
                            client.delete_address(addr["address_id"])
                            st.rerun()
        else:
            st.info("No saved delivery addresses yet.")

        st.subheader("Add New Address")
        with st.form("add_address_form"):
            label = st.text_input("Label (e.g. Home, Work)", value="Home")
            recipient_name = st.text_input("Recipient Name")
            phone = st.text_input("Delivery Phone")
            line1 = st.text_input("Address Line 1")
            line2 = st.text_input("Address Line 2 (optional)")
            city = st.text_input("City")
            state = st.text_input("State")
            postal_code = st.text_input("Postal Code")
            country = st.text_input("Country", value="India")
            is_default = st.checkbox("Set as default delivery address", value=True)
            add_btn = st.form_submit_button("Add Address", type="primary")

        if add_btn:
            try:
                client.add_address(
                    {
                        "label": label,
                        "recipient_name": recipient_name,
                        "phone": phone,
                        "line1": line1,
                        "line2": line2 or None,
                        "city": city,
                        "state": state,
                        "postal_code": postal_code,
                        "country": country,
                        "is_default": is_default,
                    }
                )
                st.session_state.pop("addresses", None)
                st.rerun()
            except APIError as e:
                st.error(str(e))