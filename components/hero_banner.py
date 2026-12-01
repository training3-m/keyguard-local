"""The Shop's hero banner: a mini keypad that "types" a PIN and unlocks (02-ui-ux.md §2, UX-04).

Pure HTML + CSS (styles in assets/styles/theme.css, classes start with "kg-hero"). No script and no
user data inside, so nothing here can break the shop. The animation plays once, about one step
every 0.6 s (well under the 3-per-second flash limit), and people who ask for reduced motion see
the finished, unlocked keypad straight away.
"""

from __future__ import annotations

import streamlit as st

# The keys in keypad order, and which ones light up while the demo PIN is "typed" (with their delay).
_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"]
_PRESSES = {"2": 0.6, "0": 1.2, "7": 1.8, "5": 2.4}  # seconds after the page opens


def _keypad_html() -> str:
    keys = "".join(
        f'<span class="kg-hero-key{" kg-hero-press" if k in _PRESSES else ""}"'
        + (f' style="--d:{_PRESSES[k]}s"' if k in _PRESSES else "")
        + f">{k}</span>"
        for k in _KEYS
    )
    dots = "".join(f'<span class="kg-hero-dot" style="--d:{d}s"></span>' for d in _PRESSES.values())
    return (
        '<div class="kg-hero-pad" aria-hidden="true">'
        '<div class="kg-hero-status"><span class="kg-hero-led"></span>'
        '<span class="kg-hero-word"><span class="kg-hero-locked">LOCKED</span>'
        '<span class="kg-hero-unlocked">UNLOCKED</span></span></div>'
        f'<div class="kg-hero-dots">{dots}</div>'
        f'<div class="kg-hero-keys">{keys}</div>'
        "</div>"
    )


def hero_banner() -> None:
    """Shows the banner at the top of the shop. Takes no arguments; the text is fixed demo copy."""
    st.html(
        '<section class="kg-hero">'
        '<div class="kg-hero-text">'
        '<p class="kg-hero-eyebrow">Demo store · fictional drives</p>'
        '<p class="kg-hero-title">Your files, behind a keypad.</p>'
        '<p class="kg-hero-sub">Type your PIN on the drive itself: no app, no password manager. '
        "Part of every order goes to the Rancho Library Digital Safety Fund.</p>"
        "</div>"
        f"{_keypad_html()}"
        "</section>"
    )
