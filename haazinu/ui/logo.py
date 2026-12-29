"""Header logo: the transparent Ha'azinu mark, scaled to the slot."""
import tkinter as tk

from PIL import Image, ImageTk

from haazinu.paths import PROJECT_ROOT
from haazinu.ui.theme import ROOT_BG_COLOR
from haazinu.ui.drawing import bind_debounced_configure

LOGO_PATH = PROJECT_ROOT / "brand" / "Haazinu.png"
# App parchment. The file itself has no background.
_PARCHMENT = (247, 242, 231, 255)


def create_logo(parent):
    """Header logo, left-aligned in its slot."""
    logo = tk.Label(
        parent,
        bg=ROOT_BG_COLOR,
        anchor="w",
        bd=0,
        highlightthickness=0,
    )
    source = Image.open(LOGO_PATH).convert("RGBA")
    logo._source = _crop_to_ink(source)
    logo._photo = None
    logo._layout_key = None
    bind_debounced_configure(logo, lambda _event: redraw_logo(logo))
    return logo


def redraw_logo(logo):
    width = logo.winfo_width()
    height = logo.winfo_height()
    if width < 2 or height < 2:
        return
    layout_key = (width, height)
    if logo._layout_key == layout_key:
        return
    logo._layout_key = layout_key

    src_w, src_h = logo._source.size
    scale = min(width / src_w, height / src_h)
    resized = logo._source.resize(
        (max(1, int(src_w * scale)), max(1, int(src_h * scale))),
        Image.Resampling.LANCZOS,
    )
    sheet = Image.new("RGBA", resized.size, _PARCHMENT)
    sheet.alpha_composite(resized)
    logo._photo = ImageTk.PhotoImage(sheet)
    logo.configure(image=logo._photo)


def _crop_to_ink(image, pad_ratio=0.03):
    """Drop the empty margin so the mark fills the header."""
    mask = image.getchannel("A").point(lambda pixel: 255 if pixel > 16 else 0)
    box = mask.getbbox()
    if box is None:
        return image
    left, top, right, bottom = box
    pad_x = int((right - left) * pad_ratio)
    pad_y = int((bottom - top) * pad_ratio)
    return image.crop((
        max(0, left - pad_x),
        max(0, top - pad_y),
        min(image.width, right + pad_x),
        min(image.height, bottom + pad_y),
    ))
