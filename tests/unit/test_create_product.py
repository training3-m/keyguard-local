"""U3-03 · US-MGT-03 Add product (validation/products.py, services/admin_products.create_product,
components/product_form.py on Manage > Products)."""

import pytest
from postgrest.exceptions import APIError
from streamlit.testing.v1 import AppTest

from services.admin_products import ProductError, create_product
from tests.conftest import APP_FILE
from validation.products import parse_specs, product_errors

GOOD = {
    "sku": "KG-PRO-512", "name": "KeyGuard Pro 512 GB", "category": "Pro", "capacity_gb": 512,
    "color": "Black", "description": "Big one.", "specs": {}, "price_cents": 19900,
    "community_gift_cents": 800, "stock_qty": 12, "image_url": None, "is_active": True,
}

# ---------------------------------------------------------------- validation


def test_good_product_has_no_errors():
    assert product_errors(GOOD) == {}


@pytest.mark.parametrize(("field", "value"), [
    ("sku", "kg pro"), ("sku", "AB"), ("name", "X"), ("category", "Toys"), ("capacity_gb", 0),
    ("price_cents", 0), ("stock_qty", -1), ("image_url", "http://x.example/a.png"),
])
def test_each_bad_field_is_named(field, value):
    assert field in product_errors({**GOOD, field: value})


def test_gift_can_be_zero_or_the_price_but_not_more():
    assert product_errors({**GOOD, "community_gift_cents": 0}) == {}
    assert product_errors({**GOOD, "community_gift_cents": 19900}) == {}
    assert "community_gift_cents" in product_errors({**GOOD, "community_gift_cents": 19901})


def test_accessory_may_have_no_capacity():
    assert product_errors({**GOOD, "capacity_gb": None, "category": "Accessories"}) == {}


def test_specs_lines_become_a_dict():
    specs, error = parse_specs("Encryption: AES-256\n\nPIN length: 6-15 digits")
    assert error is None
    assert specs == {"encryption": "AES-256", "pin_length": "6-15 digits"}


def test_specs_line_without_colon_is_an_error():
    _, error = parse_specs("encryption AES-256")
    assert error is not None and "Line 1" in error


# ---------------------------------------------------------------- service


def test_create_inserts_and_returns_the_product(fake_client):
    fake_client.tables["products"].append({**GOOD, "id": 99})  # what the database sends back
    product = create_product({**GOOD, "sku": " kg-pro-512 "})
    assert product.sku == "KG-PRO-512" and product.id == 99
    assert fake_client.calls[0][:2] == ("products", "insert")
    assert fake_client.calls[0][2]["sku"] == "KG-PRO-512"


@pytest.mark.parametrize(("code", "text"), [
    ("23505", "already exists"), ("42501", "Only the owner"), ("XX000", "couldn't save"),
])
def test_database_refusals_become_friendly_messages(fake_client, monkeypatch, code, text):
    def refused(*_args, **_kwargs):
        raise APIError({"message": "raw database text", "code": code})

    monkeypatch.setattr(type(fake_client.table("products")), "execute", refused)
    with pytest.raises(ProductError, match=text) as error:
        create_product(GOOD)
    assert "raw database text" not in error.value.message


# ---------------------------------------------------------------- page


def _open(role: str, as_user) -> AppTest:
    from services.community import community_total_cents

    community_total_cents.clear()
    as_user(role)
    at = AppTest.from_file(str(APP_FILE), default_timeout=30).run()
    return at.switch_page("app_pages/manage_products.py").run()


def _fill(at: AppTest, **values) -> None:
    for key, value in values.items():
        widget = at.get("text_input") + at.get("text_area") + at.get("number_input")
        match = [w for w in widget if w.key == f"ap_{key}_0"]
        match[0].set_value(value)


def test_owner_sees_the_form_and_staff_do_not(fake_settings, fake_client, as_user):
    owner = _open("owner", as_user)
    assert [e.label for e in owner.expander] == ["Add product"]
    staff = _open("staff", as_user)
    assert not staff.expander


def test_bad_form_shows_errors_and_saves_nothing(fake_settings, fake_client, as_user):
    at = _open("owner", as_user)
    _fill(at, sku="bad sku", name="X")
    at.button[[b.label for b in at.button].index("Save product")].click().run()
    messages = [e.value for e in at.error]
    assert any("SKU must be" in m for m in messages)
    assert any("Price must be" in m for m in messages)
    assert not [c for c in fake_client.calls if c[0] == "products"]


def test_good_form_saves_and_empties(fake_settings, fake_client, as_user):
    fake_client.tables["products"].append({**GOOD, "id": 99})
    at = _open("owner", as_user)
    _fill(at, sku="kg-pro-512", name="KeyGuard Pro 512 GB", capacity=512, price=199.0, gift=8.0, stock=12)
    at.button[[b.label for b in at.button].index("Save product")].click().run()
    assert not at.exception
    inserts = [c for c in fake_client.calls if c[:2] == ("products", "insert")]
    assert len(inserts) == 1
    saved = inserts[0][2]
    assert (saved["sku"], saved["price_cents"], saved["community_gift_cents"]) == ("KG-PRO-512", 19900, 800)
    assert "Added KeyGuard Pro 512 GB (KG-PRO-512)." in [t.value for t in at.toast]
    assert at.text_input(key="ap_sku_1").value == ""  # a fresh, empty form
