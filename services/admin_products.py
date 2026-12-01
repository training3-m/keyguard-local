"""Managing the catalog (staff and owner). Owner: User 3.

The database decides who may do what (0005): staff can't change prices or gifts, only the owner can
create or delete, and nobody can change a SKU. Show the database's refusal as a friendly message.
Keep every name and parameter; fill in the bodies in the stories listed.
"""

from __future__ import annotations

import logging
from typing import Any

from postgrest.exceptions import APIError

from models.product import Product
from services import products as shop_products
from services import supabase_client

logger = logging.getLogger(__name__)

GENERIC_PRODUCT_ERROR = "We couldn't save that change right now. Please try again in a minute."


class ProductError(Exception):
    """A change to the catalog was refused. `message` is safe to show on the page."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def list_all_products(term: str = "", include_inactive: bool = True) -> list[Product]:
    """All products, hidden ones included, filtered by name or SKU (US-MGT-02, U3-01).

    Hidden products only come back for staff and the owner: the database rules (0005) give
    customers active products only, so this can't leak hidden ones even if called by mistake.
    Not cached: staff must always see the stock of right now.
    """
    result = supabase_client.get_client().table("products").select("*").order("sku").execute()
    products = [Product.from_row(dict(row)) for row in (result.data or []) if isinstance(row, dict)]

    needle = term.strip().lower()
    return [
        p for p in products
        if (include_inactive or p.is_active)
        and (not needle or needle in p.name.lower() or needle in p.sku.lower())
    ]


def create_product(data: dict[str, Any]) -> Product:
    """Adds a product (owner only). `data` has the product fields; SKU must be unique (US-MGT-03, U3-03).

    Check `data` with validation.products.product_errors first. The database checks it again,
    so its refusals are turned into friendly ProductError messages here.
    """
    sku = str(data.get("sku", "")).strip().upper()
    row = {**data, "sku": sku}
    try:
        result = supabase_client.get_client().table("products").insert(row).execute()
    except APIError as error:
        if error.code == "23505":  # unique_violation: that SKU is taken
            raise ProductError(f"A product with SKU {sku} already exists. Pick another SKU.") from None
        if error.code == "42501":  # the security rules (0005): only the owner may add products
            raise ProductError("Only the owner can add products.") from None
        if error.code == "23514":  # a CHECK rule in 0002 said no
            raise ProductError("The database refused one of the values. Check the fields and try again.") from None
        logger.exception("create_product failed for %s", sku)
        raise ProductError(GENERIC_PRODUCT_ERROR) from None

    saved = [r for r in (result.data or []) if isinstance(r, dict) and r.get("sku") == sku]
    if not saved:
        raise ProductError(GENERIC_PRODUCT_ERROR)

    shop_products._active_product_rows.clear()  # show the new drive in the shop straight away
    return Product.from_row(saved[0])


def update_products(changes: list[dict[str, Any]]) -> int:
    """Saves bulk edits from the table, each {"sku": ..., field: value}. Returns rows saved (US-MGT-04, U3-04)."""
    raise NotImplementedError("US-MGT-04: update_products (U3-04)")


def set_active(sku: str, active: bool) -> None:
    """Shows or hides a product in the shop (US-MGT-05, U3-02).

    Hiding never deletes anything: old orders still point at the product, so history is kept.
    Raises ProductError with a friendly message if the database refuses or the SKU is unknown.
    """
    wanted = sku.strip().upper()
    try:
        result = (
            supabase_client.get_client().table("products")
            .update({"is_active": active}).eq("sku", wanted).execute()
        )
    except APIError:  # never show raw database errors (NFR-SEC-08)
        logger.exception("set_active failed for %s", wanted)
        raise ProductError(GENERIC_PRODUCT_ERROR) from None

    # The security rules (0005) quietly skip rows you may not change, so 0 rows back means
    # "not found or not allowed". Tell the user instead of pretending it worked.
    if not result.data:
        raise ProductError(f"Product {wanted} was not changed. It may not exist, "
                           "or your account can't change it.")

    # The shop keeps its product list for 30 seconds; clear it so the change shows at once.
    shop_products._active_product_rows.clear()


def delete_product(sku: str) -> None:
    """Deletes a product that was never ordered (owner only); otherwise explain to deactivate (US-MGT-06, U3-06)."""
    raise NotImplementedError("US-MGT-06: delete_product (U3-06)")
