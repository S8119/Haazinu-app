"""
Loads the bundled OFL Hebrew font for this process.

Bundled font (see license file in fonts/):
- Frank Ruhl Libre — SIL OFL (classic chumash-style letters)

We keep the license file next to the .ttf and do not rename
Reserved Font Names.
"""
import sys

from haazinu.paths import PROJECT_ROOT

FONTS_DIR = PROJECT_ROOT / "fonts"
# Use the static Regular face. The variable .ttf smushes Hebrew in Tk.
FRANK_RUHL = FONTS_DIR / "FrankRuhlLibre-Regular.ttf"

HEBREW_FAMILY_NAMES = (
    "Frank Ruhl Libre",
)

_load_attempted = False


def load_bundled_hebrew_fonts():
    """
    Make the bundled Hebrew font available to Tk for this run.

    On Windows, register the .ttf with GDI for this process only.
    Later calls skip that step, because the font is already registered.
    hebrew_font_family() then checks whether Tk can actually use it.
    """
    global _load_attempted
    if _load_attempted or sys.platform != "win32":
        return
    _load_attempted = True

    if not FRANK_RUHL.exists():
        return

    import ctypes
    add_font = ctypes.windll.gdi32.AddFontResourceExW
    # FR_PRIVATE = 0x10: only this process sees the font.
    FR_PRIVATE = 0x10
    add_font(str(FRANK_RUHL), FR_PRIVATE, 0)
