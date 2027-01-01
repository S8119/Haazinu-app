# Small shared helpers for drawing on canvases.

from haazinu.ui.theme import darken_hex, HOVER_DARKEN, PRESS_DARKEN

MIN_FONT_PIXELS = 8
CONFIGURE_DEBOUNCE_MS = 40


def bind_debounced_configure(widget, callback, delay_ms=CONFIGURE_DEBOUNCE_MS):
    """
    Redraw this widget after a resize, once the size has stopped changing.

    Tkinter sends a <Configure> event every time a widget's size or position
    changes. Dragging the window edge can fire dozens of those in a row.
    Redrawing on every event makes the window feel slow.

    This helper waits a short pause (40 milliseconds by default). If another
    resize arrives during that pause, the wait starts over. The callback runs
    only after the pause finishes with no new resize, so the widget redraws
    once at the final size.
    """
    job = {"id": None}

    def on_configure(event):
        if event.widget is not widget:
            return
        if job["id"] is not None:
            try:
                widget.after_cancel(job["id"])
            except Exception:
                pass
        job["id"] = widget.after(delay_ms, lambda: callback(event))

    widget.bind("<Configure>", on_configure)
    return on_configure


def rounded_rectangle_points(x1, y1, x2, y2, radius):
    """Polygon points that, drawn with smooth=True, make a rounded rectangle."""
    radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    return [
        x1 + radius, y1, x1 + radius, y1,
        x2 - radius, y1, x2 - radius, y1,
        x2, y1, x2, y1 + radius,
        x2, y1 + radius, x2, y2 - radius,
        x2, y2 - radius, x2, y2,
        x2 - radius, y2, x2 - radius, y2,
        x1 + radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius,
        x1, y2 - radius, x1, y1 + radius,
        x1, y1 + radius, x1, y1
    ]


def create_rounded_rectangle(canvas, x1, y1, x2, y2, radius, **options):
    """Draw a rounded rectangle on the canvas and return its item id."""
    return canvas.create_polygon(
        rounded_rectangle_points(x1, y1, x2, y2, radius),
        smooth=True, **options
    )


def resize_rounded_rectangle(canvas, item, x1, y1, x2, y2, radius):
    """Move/resize an existing rounded rectangle (item is an id or a tag)."""
    canvas.coords(item, *rounded_rectangle_points(x1, y1, x2, y2, radius))


def fit_font_size(width, height, height_ratio, width_ratio):
    """
    Font size that scales with the widget (negative = Tk pixel size).
    Uses the smaller of height*height_ratio and width*width_ratio.
    """
    return -max(
        MIN_FONT_PIXELS,
        int(min(height * height_ratio, width * width_ratio)),
    )


def set_canvas_fills(canvas, fill, tag="background"):
    """Store idle/hover/press colors and paint the idle color."""
    canvas.base_fill = fill
    canvas.hover_fill = darken_hex(fill, HOVER_DARKEN)
    canvas.press_fill = darken_hex(fill, PRESS_DARKEN)
    if getattr(canvas, "_pressed", False):
        canvas.itemconfigure(tag, fill=canvas.press_fill)
    else:
        canvas.itemconfigure(tag, fill=fill)


def bind_clickable(canvas, command, fill, tag="background"):
    """
    Make a canvas behave like a button: hover, press, click on release.
    Skips hover/press/click while canvas.enabled is False (if set).
    """
    canvas.configure(cursor="hand2")
    canvas._pressed = False
    if not hasattr(canvas, "enabled"):
        canvas.enabled = True
    set_canvas_fills(canvas, fill, tag)

    def is_enabled():
        return getattr(canvas, "enabled", True)

    def on_enter(_event):
        if is_enabled() and not canvas._pressed:
            canvas.itemconfigure(tag, fill=canvas.hover_fill)

    def on_leave(_event):
        canvas._pressed = False
        canvas.itemconfigure(tag, fill=canvas.base_fill)

    def on_press(_event):
        if not is_enabled():
            return
        canvas._pressed = True
        canvas.itemconfigure(tag, fill=canvas.press_fill)

    def on_release(event):
        was_pressed = canvas._pressed
        canvas._pressed = False
        canvas.itemconfigure(tag, fill=canvas.base_fill)
        inside = (0 <= event.x <= canvas.winfo_width()
                  and 0 <= event.y <= canvas.winfo_height())
        if was_pressed and is_enabled() and command is not None and inside:
            command(event)

    canvas.bind("<Enter>", on_enter)
    canvas.bind("<Leave>", on_leave)
    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<ButtonRelease-1>", on_release)
