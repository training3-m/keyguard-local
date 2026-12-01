"""The owner's Add product form on Manage > Products (US-MGT-03, U3-03). Owner: User 3.

Staff never see this form (02-ui-ux.md §4.10), and the database only lets the owner insert (0005).
Pattern (like checkout): on Save, check the fields, keep any errors in session_state and redraw so
each message sits under its own field. After a save, the form gets a new key so it starts empty.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from services.admin_products import ProductError, create_product
from validation.products import CATEGORIES, parse_specs, product_errors

_ERRORS = "add_product_errors"  # {field: message} from the last Save
_ROUND = "add_product_round"  # goes up by 1 after each save, which gives an empty form
_TOAST = "add_product_toast"


def _field_error(errors: dict[str, str], field: str) -> None:
    if field in errors:
        st.error(errors[field], icon=":material/error:")


def _cents(dollars: float | None) -> int:
    """$12.34 -> 1234. round() avoids 19.99 * 100 = 1998.9999."""
    return round((dollars or 0) * 100)


def _collect(n: int) -> tuple[dict[str, Any], str | None]:
    """Reads the widgets into a row for the products table, plus a specs error if any."""
    state = st.session_state
    specs, specs_error = parse_specs(state.get(f"ap_specs_{n}", ""))
    capacity = state.get(f"ap_capacity_{n}")
    data = {
        "sku": state.get(f"ap_sku_{n}", "").strip().upper(),
        "name": state.get(f"ap_name_{n}", "").strip(),
        "category": state.get(f"ap_category_{n}"),
        "capacity_gb": int(capacity) if capacity else None,
        "color": state.get(f"ap_color_{n}", "").strip() or None,
        "description": state.get(f"ap_description_{n}", "").strip() or None,
        "specs": specs,
        "price_cents": _cents(state.get(f"ap_price_{n}")),
        "community_gift_cents": _cents(state.get(f"ap_gift_{n}")),
        "stock_qty": int(state.get(f"ap_stock_{n}") or 0),
        "image_url": state.get(f"ap_image_{n}", "").strip() or None,
        "is_active": bool(state.get(f"ap_active_{n}", True)),
    }
    return data, specs_error


def _save(n: int) -> None:
    """Runs when Save is clicked (before the page redraws)."""
    data, specs_error = _collect(n)
    errors = product_errors(data)
    if specs_error:
        errors["specs"] = specs_error
    if errors:
        st.session_state[_ERRORS] = errors
        return
    try:
        product = create_product(data)
    except ProductError as error:
        st.session_state[_ERRORS] = {"form": error.message}
        return
    st.session_state.pop(_ERRORS, None)
    st.session_state[_ROUND] = n + 1  # fresh, empty form
    st.session_state[_TOAST] = f"Added {product.name} ({product.sku})."


def product_form() -> None:
    """Shows the "Add product" panel. Call it only for the owner."""
    if toast := st.session_state.pop(_TOAST, None):
        st.toast(toast, icon=":material/check_circle:")

    errors: dict[str, str] = st.session_state.get(_ERRORS, {})
    n = st.session_state.get(_ROUND, 0)

    with st.expander("Add product", icon=":material/add:", expanded=bool(errors)):
        with st.form(f"add_product_{n}", border=False):
            left, right = st.columns(2)
            with left:
                st.text_input("SKU", placeholder="KG-PRO-512", max_chars=20, key=f"ap_sku_{n}",
                              help="Capital letters, digits and dashes. It can't be changed later.")
                _field_error(errors, "sku")
            with right:
                st.text_input("Name", max_chars=120, key=f"ap_name_{n}")
                _field_error(errors, "name")

            left, middle, right = st.columns(3)
            with left:
                st.selectbox("Category", CATEGORIES, key=f"ap_category_{n}")
                _field_error(errors, "category")
            with middle:
                st.number_input("Capacity (GB)", min_value=0, step=1, value=None, key=f"ap_capacity_{n}",
                                help="Leave empty for accessories.")
                _field_error(errors, "capacity_gb")
            with right:
                st.text_input("Color", max_chars=40, key=f"ap_color_{n}")

            st.text_area("Description", max_chars=1000, key=f"ap_description_{n}")
            st.text_area("Specs (one per line)", key=f"ap_specs_{n}", height=110,
                         placeholder="encryption: AES-256 hardware\npin_length: 6-15 digits\nwarranty: 3 years")
            _field_error(errors, "specs")

            left, middle, right = st.columns(3)
            with left:
                st.number_input("Price ($)", min_value=0.0, step=1.0, format="%.2f", value=None,
                                key=f"ap_price_{n}")
                _field_error(errors, "price_cents")
            with middle:
                st.number_input("To Rancho Library ($ per drive)", min_value=0.0, step=0.5, format="%.2f",
                                value=0.0, key=f"ap_gift_{n}", help="Between $0 and the price.")
                _field_error(errors, "community_gift_cents")
            with right:
                st.number_input("Stock", min_value=0, step=1, value=0, key=f"ap_stock_{n}")
                _field_error(errors, "stock_qty")

            st.text_input("Image link (optional)", placeholder="https://…", key=f"ap_image_{n}",
                          help="Uploading a picture comes in a later story (US-MGT-07).")
            _field_error(errors, "image_url")
            st.checkbox("Show in the shop right away", value=True, key=f"ap_active_{n}")

            _field_error(errors, "form")
            st.form_submit_button("Save product", type="primary", icon=":material/save:",
                                  on_click=_save, args=(n,))
