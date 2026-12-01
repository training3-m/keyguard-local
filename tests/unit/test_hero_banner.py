"""Shop hero banner (components/hero_banner.py): shows on the catalog, not on a product page."""

from streamlit.testing.v1 import AppTest

from components.hero_banner import _keypad_html
from tests.conftest import APP_FILE


def test_keypad_has_twelve_keys_and_four_pin_dots():
    html = _keypad_html()
    assert html.count('<span class="kg-hero-key') == 12
    assert html.count('class="kg-hero-dot"') == 4


def test_pin_steps_are_slow_enough_for_motion_safety():
    # CLAUDE.md: nothing flashes more than 3 times a second, so key presses are >= 1/3 s apart.
    from components.hero_banner import _PRESSES

    delays = sorted(_PRESSES.values())
    assert all(b - a >= 1 / 3 for a, b in zip(delays, delays[1:]))


def _shop(query: dict | None = None) -> AppTest:
    from services.community import community_total_cents

    community_total_cents.clear()
    at = AppTest.from_file(str(APP_FILE), default_timeout=30)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    return at.run()


def _has_banner(at: AppTest) -> bool:
    return any("Your files, behind a keypad." in str(el.proto) for el in at.get("html"))


def test_banner_shows_on_the_shop(fake_settings, fake_client, as_user):
    as_user(None)
    at = _shop()
    assert not at.exception
    assert _has_banner(at)


def test_banner_hidden_on_a_product_page(fake_settings, fake_client, as_user):
    as_user(None)
    at = _shop({"sku": "KG-PRO-64"})
    assert not at.exception
    assert not _has_banner(at)


def test_theme_css_has_no_less_than_sign():
    # Streamlit cleans st.html with DOMPurify, which throws away a <style> block whose text
    # contains "<" + a letter (like "<key>"). That silently switched off every effect once.
    from components.app_header import _THEME_CSS

    assert "<" not in _THEME_CSS.read_text(encoding="utf-8")
