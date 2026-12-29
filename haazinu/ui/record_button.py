from pathlib import Path

import tkinter as tk

from haazinu.audio.recorder import start_recording, stop_recording
from haazinu.ui.theme import ROOT_BG_COLOR, NAVY_COLOR, WHITE_COLOR, RECORDING_COLOR
from haazinu.ui.drawing import (create_rounded_rectangle, resize_rounded_rectangle,
                                set_canvas_fills)
from haazinu.ui.layout import RECORD_BUTTON_HEIGHT_RATIO

INITIAL_SIZE = 100
CORNER_RADIUS_RATIO = 0.20
ICON_COLOR = WHITE_COLOR
OUTPUT_FILENAME = "student_recording.wav"

MIC_VERTICAL_SHIFT = 0.04
MIC_CAPSULE_HALF_WIDTH = 0.13
MIC_CAPSULE_TOP = 0.16
MIC_CAPSULE_BOTTOM = 0.56
MIC_CRADLE_HALF_WIDTH = 0.22
MIC_CRADLE_TOP = 0.30
MIC_CRADLE_BOTTOM = 0.66
MIC_STEM_BOTTOM = 0.76
MIC_BASE_HALF_WIDTH = 0.12
MIC_LINE_WIDTH_RATIO = 0.045
STOP_SQUARE_RATIO = 0.32


def create_record_button(parent):
    """Rounded record/stop button; size and icon fill in on first resize."""
    record_button = tk.Canvas(
        parent,
        width=INITIAL_SIZE,
        height=INITIAL_SIZE,
        bg=ROOT_BG_COLOR,
        highlightthickness=0,
        cursor="hand2",
    )
    create_rounded_rectangle(
        record_button, 0, 0, 1, 1, 1,
        fill=NAVY_COLOR, outline="", tags="background")
    set_canvas_fills(record_button, NAVY_COLOR)
    record_button._draw_key = None
    return record_button


def resize_record_button(record_button, window_height):
    side = int(window_height * RECORD_BUTTON_HEIGHT_RATIO)
    record_button.place_configure(width=side, height=side)


def redraw_record_button(record_button, is_recording):
    width = record_button.winfo_width()
    height = record_button.winfo_height()
    draw_key = (width, height, is_recording)
    if record_button._draw_key == draw_key:
        return
    record_button._draw_key = draw_key

    fill = RECORDING_COLOR if is_recording else NAVY_COLOR
    resize_rounded_rectangle(
        record_button, "background", 0, 0, width, height,
        min(width, height) * CORNER_RADIUS_RATIO)
    set_canvas_fills(record_button, fill)
    set_record_button_icon(record_button, is_recording)


def handle_record_button_click(record_button, state):
    toggle_recording(state)
    record_button._draw_key = None
    redraw_record_button(record_button, state.is_recording)
    return state


def toggle_recording(state):
    """Start if idle; stop and save if recording. Mutates state in place."""
    if not state.is_recording:
        start_recording(state)
        return
    stop_recording(state, OUTPUT_FILENAME)


def delete_student_recording():
    Path(OUTPUT_FILENAME).unlink(missing_ok=True)


def set_record_button_icon(record_button, is_recording):
    record_button.delete("icon")
    if is_recording:
        draw_stop_icon(record_button)
    else:
        draw_microphone_icon(record_button)


def draw_stop_icon(canvas):
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    half_side = min(width, height) * STOP_SQUARE_RATIO / 2
    center_x = width / 2
    center_y = height / 2
    create_rounded_rectangle(
        canvas,
        center_x - half_side, center_y - half_side,
        center_x + half_side, center_y + half_side,
        half_side * 0.25,
        fill=ICON_COLOR, outline="", tags="icon",
    )


def draw_microphone_icon(canvas):
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    size = min(width, height)
    center_x = width / 2
    origin_y = (height - size) / 2 + size * MIC_VERTICAL_SHIFT
    line_width = max(2, round(size * MIC_LINE_WIDTH_RATIO))

    capsule_half_width = size * MIC_CAPSULE_HALF_WIDTH
    capsule_top = origin_y + size * MIC_CAPSULE_TOP
    capsule_bottom = origin_y + size * MIC_CAPSULE_BOTTOM
    cradle_half_width = size * MIC_CRADLE_HALF_WIDTH
    cradle_top = origin_y + size * MIC_CRADLE_TOP
    cradle_bottom = origin_y + size * MIC_CRADLE_BOTTOM
    stem_bottom = origin_y + size * MIC_STEM_BOTTOM
    base_half_width = size * MIC_BASE_HALF_WIDTH

    create_rounded_rectangle(
        canvas,
        center_x - capsule_half_width, capsule_top,
        center_x + capsule_half_width, capsule_bottom,
        capsule_half_width,
        fill=ICON_COLOR, outline="", tags="icon",
    )
    canvas.create_arc(
        center_x - cradle_half_width, cradle_top,
        center_x + cradle_half_width, cradle_bottom,
        start=180, extent=180, style="arc",
        outline=ICON_COLOR, width=line_width, tags="icon",
    )
    canvas.create_line(
        center_x, cradle_bottom, center_x, stem_bottom,
        fill=ICON_COLOR, width=line_width, capstyle="round", tags="icon",
    )
    canvas.create_line(
        center_x - base_half_width, stem_bottom,
        center_x + base_half_width, stem_bottom,
        fill=ICON_COLOR, width=line_width, capstyle="round", tags="icon",
    )
