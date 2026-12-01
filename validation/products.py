"""Checks for the Add product form (US-MGT-03 AC1). Owner: User 3.

Friendly messages under each field. The database (0002 CHECK rules, 0005 owner-only insert) checks
the same things again, so a skipped check here can never save a bad product.
"""

from __future__ import annotations

import re
from typing import Any

SKU_PATTERN = re.compile(r"^[A-Z0-9-]{3,20}$")  # same rule as the products table (0002)
CATEGORIES = ["Essentials", "Pro", "Community", "Bulk", "Accessories"]  # same list as 0002
NAME_MIN, NAME_MAX = 2, 120


def parse_specs(text: str) -> tuple[dict[str, str], str | None]:
    """Turns lines like "encryption: AES-256" into a dict. Returns (specs, error message or None)."""
    specs: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue  # blank lines are fine
        key, colon, value = line.partition(":")
        if not colon or not key.strip() or not value.strip():
            return {}, f'Line {number} needs the form "name: value", for example "encryption: AES-256".'
        # Keys are stored like the seed data: lower case with underscores (pin_length).
        specs[key.strip().lower().replace(" ", "_")] = value.strip()
    return specs, None


def product_errors(data: dict[str, Any]) -> dict[str, str]:
    """Every problem with a new product, as {field: message}. Empty dict = OK to save.

    `data` uses the table's column names; money is in cents.
    """
    errors: dict[str, str] = {}

    if not SKU_PATTERN.match(str(data.get("sku", ""))):
        errors["sku"] = "SKU must be 3 to 20 characters: capital letters, digits and dashes (KG-PRO-512)."

    if not NAME_MIN <= len(str(data.get("name", "")).strip()) <= NAME_MAX:
        errors["name"] = f"Name must be {NAME_MIN} to {NAME_MAX} characters."

    if data.get("category") not in CATEGORIES:
        errors["category"] = "Pick a category."

    capacity = data.get("capacity_gb")
    if capacity is not None and capacity <= 0:
        errors["capacity_gb"] = "Capacity must be more than 0 GB (leave it empty for accessories)."

    price = int(data.get("price_cents") or 0)
    gift = int(data.get("community_gift_cents") or 0)
    if price <= 0:
        errors["price_cents"] = "Price must be more than $0.00."
    if gift < 0 or (price > 0 and gift > price):
        errors["community_gift_cents"] = "The library gift must be between $0.00 and the price."

    if int(data.get("stock_qty") or 0) < 0:
        errors["stock_qty"] = "Stock can't be negative."

    image = str(data.get("image_url") or "")
    if image and not image.startswith("https://"):
        errors["image_url"] = "Image link must start with https:// (or leave it empty)."

    return errors
