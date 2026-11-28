import os
from typing import Any, Dict, List, Optional
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")


class APIError(Exception):
    pass


class APIClient:
    def __init__(self, token: Optional[str] = None):
        self.base_url = API_BASE_URL.rstrip("/")
        self.token = token

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, method: str, path: str, **kwargs) -> Any:
        url = f"{self.base_url}{path}"
        try:
            resp = requests.request(method, url, headers=self._headers(), timeout=60, **kwargs)
        except requests.RequestException as exc:
            raise APIError(f"Could not reach backend server at {self.base_url}: {exc}")

        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            raise APIError(str(detail))

        return resp.json()

    # --- Auth ---
    def register(self, full_name: str, email: str, phone: Optional[str], password: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/auth/register",
            json={"full_name": full_name, "email": email, "phone": phone or None, "password": password},
        )

    def login(self, email: str, password: str) -> Dict[str, Any]:
        return self._request("POST", "/auth/login", json={"email": email, "password": password})

    # --- Users & Addresses ---
    def get_profile(self) -> Dict[str, Any]:
        return self._request("GET", "/users/me")

    def update_profile(self, full_name: str, email: str, phone: Optional[str]) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            "/users/me",
            json={"full_name": full_name, "email": email, "phone": phone or None},
        )

    def change_password(self, current_password: str, new_password: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/users/me/password",
            json={"current_password": current_password, "new_password": new_password},
        )

    def list_addresses(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/users/me/addresses")

    def add_address(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/users/me/addresses", json=payload)

    def set_default_address(self, address_id: str) -> Dict[str, Any]:
        return self._request("PATCH", f"/users/me/addresses/{address_id}", json={"is_default": True})

    def delete_address(self, address_id: str) -> Dict[str, Any]:
        return self._request("DELETE", f"/users/me/addresses/{address_id}")

    # --- Agent & Recommendations ---
    def agent_chat(self, message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        return self._request("POST", "/agent/chat", json={"message": message, "session_id": session_id})

    def select_recommendation(
        self, session_id: str, product_id: str, quantity: int = 1, address_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/recommendations/select",
            json={
                "session_id": session_id,
                "product_id": product_id,
                "quantity": quantity,
                "address_id": address_id,
            },
        )

    # --- Orders & Payments ---
    def list_orders(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/users/me/orders")

    def get_order_detail(self, order_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/orders/{order_id}")

    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        return self._request("POST", f"/orders/{order_id}/cancel")

    def approve_payment(self, order_id: str, total_amount: float, summary_version: int) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/payments/{order_id}/approval",
            json={
                "total_amount": total_amount,
                "summary_version": summary_version,
                "confirmation_text": "Proceed",
            },
        )

    def process_payment(self, order_id: str, idempotency_key: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/payments/{order_id}/process",
            json={"idempotency_key": idempotency_key},
        )


    # --- Products ---
    def search_products(
        self, category: Optional[str] = None, max_price: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        payload: Dict[str, Any] = {}
        if category and category != "All":
            payload["category"] = category
        if max_price and max_price > 0:
            payload["max_price"] = max_price
        return self._request("POST", "/products/search", json=payload)