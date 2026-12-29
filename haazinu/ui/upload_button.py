import tkinter as tk

from haazinu.ui.theme import (ROOT_BG_COLOR, PANEL_COLOR, NAVY_COLOR,
                              MUTED_TEXT_COLOR, FONT_FAMILY, CARD_BORDER_COLOR)
from haazinu.ui.drawing import (create_rounded_rectangle, resize_rounded_rectangle,
                                fit_font_size, bind_debounced_configure)

TITLE_TEXT = "Choose Teacher Recording"
NO_FILE_TEXT = "No file chosen"

CORNER_RADIUS_RATIO = 0.16
MAIN_HEIGHT_RATIO = 0.36
MAIN_WIDTH_RATIO = 0.055
SUB_HEIGHT_RATIO = 0.24
SUB_WIDTH_RATIO = 0.050
MAIN_TEXT_Y_RATIO = 0.36
SUB_TEXT_Y_RATIO = 0.70


def create_upload_button(parent):
    """Short title plus the current teacher filename."""
    upload_button = tk.Canvas(
        parent, bg=ROOT_BG_COLOR, highlightthickness=0, cursor="hand2")
    create_rounded_rectangle(
        upload_button, 0, 0, 1, 1, 1,
        fill=PANEL_COLOR, outline=CARD_BORDER_COLOR, width=1, tags="background")
    upload_button.create_text(
        0, 0, text=TITLE_TEXT, fill=NAVY_COLOR, tags="title_text")
    upload_button.create_text(
        0, 0, text=NO_FILE_TEXT, fill=MUTED_TEXT_COLOR, tags="filename_text")
    upload_button.chosen_name = None
    bind_debounced_configure(
        upload_button, lambda _event: redraw_upload_button(upload_button))
    return upload_button


def set_upload_button_filename(upload_button, filename):
    """Update the subtitle once a teacher recording is in use."""
    if filename:
        upload_button.chosen_name = filename
        upload_button.itemconfigure(
            "filename_text", text=filename, fill=NAVY_COLOR)
    else:
        upload_button.chosen_name = None
        upload_button.itemconfigure(
            "filename_text", text=NO_FILE_TEXT, fill=MUTED_TEXT_COLOR)
    redraw_upload_button(upload_button)


def redraw_upload_button(upload_button):
    width = upload_button.winfo_width()
    height = upload_button.winfo_height()
    if width < 2 or height < 2:
        return
    resize_rounded_rectangle(
        upload_button, "background", 1, 1, width - 1, height - 1,
        height * CORNER_RADIUS_RATIO)

    main_size = fit_font_size(width, height, MAIN_HEIGHT_RATIO, MAIN_WIDTH_RATIO)
    sub_size = fit_font_size(width, height, SUB_HEIGHT_RATIO, SUB_WIDTH_RATIO)

    upload_button.coords("title_text", width / 2, height * MAIN_TEXT_Y_RATIO)
    upload_button.itemconfigure(
        "title_text", font=(FONT_FAMILY, main_size, "bold"))
    upload_button.coords("filename_text", width / 2, height * SUB_TEXT_Y_RATIO)
    upload_button.itemconfigure(
        "filename_text", font=(FONT_FAMILY, sub_size))
    if upload_button.chosen_name:
        upload_button.itemconfigure(
            "filename_text", text=upload_button.chosen_name, fill=NAVY_COLOR)
    else:
        upload_button.itemconfigure(
            "filename_text", text=NO_FILE_TEXT, fill=MUTED_TEXT_COLOR)
