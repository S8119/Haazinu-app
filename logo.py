import tkinter as tk

from theme import ROOT_BG_COLOR, NAVY_COLOR, FONT_FAMILY
from drawing import fit_font_size, bind_debounced_configure

WORDMARK = "Learn to Lein"
TEXT_HEIGHT_RATIO = 0.55
TEXT_WIDTH_RATIO = 0.12


def create_logo(parent):
    """Header wordmark."""
    logo = tk.Label(
        parent,
        text=WORDMARK,
        bg=ROOT_BG_COLOR,
        fg=NAVY_COLOR,
        anchor="w",
        font=(FONT_FAMILY, 22, "bold"),
    )
    logo._layout_key = None
    bind_debounced_configure(logo, lambda _event: redraw_logo(logo))
    return logo


def redraw_logo(logo):
    width = logo.winfo_width()
    height = logo.winfo_height()
    layout_key = (width, height)
    if logo._layout_key == layout_key:
        return
    logo._layout_key = layout_key
    size = fit_font_size(width, height, TEXT_HEIGHT_RATIO, TEXT_WIDTH_RATIO)
    logo.configure(font=(FONT_FAMILY, size, "bold"))
