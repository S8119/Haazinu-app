"""
Your Recordings popup: browse, preview, rename, delete, or use a teacher WAV.
Styled to match the main parchment / navy practice window.
"""
import tkinter as tk
from tkinter import simpledialog

from haazinu.audio.player import play_wav, stop_playback
from haazinu.audio.uploader import (list_teacher_recordings, add_teacher_recording,
                                    rename_teacher_recording,
                                    delete_teacher_recording)
from haazinu.paths import PROJECT_ROOT
from haazinu.ui.theme import (ROOT_BG_COLOR, PANEL_COLOR, NAVY_COLOR,
                              MUTED_TEXT_COLOR, FONT_FAMILY, ACCENT_BLUE,
                              WHITE_COLOR, CARD_BORDER_COLOR, DISABLED_FILL,
                              darken_hex)
from haazinu.ui.drawing import (create_rounded_rectangle, resize_rounded_rectangle,
                                set_canvas_fills, bind_clickable)

POPUP_TITLE = "Your Recordings"
EMPTY_TEXT = "No recordings yet — add one to get started"
CONVERT_NOTE = (
    "Added files are converted and saved as .wav. "
    "(WAV, MP3, M4A/AAC, and OGG/Opus are supported.)"
)
ADD_TEXT = "Add Recording"
PREVIEW_TEXT = "Preview"
RENAME_TEXT = "Rename"
DELETE_TEXT = "Delete"
USE_TEXT = "Use this Recording"

WINDOW_WIDTH = 480
WINDOW_HEIGHT = 520
ROW_HEIGHT = 48
CORNER_RADIUS = 14
BUTTON_HEIGHT = 48
PRIMARY_WIDTH = 178 # For Use this Recording button
SECONDARY_WIDTH = 100 # For Preview, Rename, and Delete buttons
ADD_WIDTH = 148 # For Add Recording button
SUBTITLE_TEXT = "Choose a teacher recording to practice with"


def open_recordings_popup(parent, on_use):
    """
    Open a modal Your Recordings window.
    on_use(path) is called when the user confirms Use this Recording.
    """
    root = parent.winfo_toplevel()
    stop_playback()

    popup = tk.Toplevel(root)
    popup.title(POPUP_TITLE)
    popup.configure(bg=ROOT_BG_COLOR)
    popup.transient(root)
    popup.grab_set()
    popup.resizable(False, False)

    root.update_idletasks()
    x = root.winfo_rootx() + max(0, (root.winfo_width() - WINDOW_WIDTH) // 2)
    y = root.winfo_rooty() + max(0, (root.winfo_height() - WINDOW_HEIGHT) // 2)
    popup.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{x}+{y}")

    state = {
        "paths": [],
        "selected": None,
        "rows": [],
    }

    header = tk.Frame(popup, bg=ROOT_BG_COLOR)
    header.pack(fill="x", padx=24, pady=(22, 6))
    tk.Label(
        header,
        text=POPUP_TITLE,
        bg=ROOT_BG_COLOR,
        fg=NAVY_COLOR,
        font=(FONT_FAMILY, 18, "bold"),
        anchor="w",
    ).pack(fill="x")

    subtitle_row = tk.Frame(header, bg=ROOT_BG_COLOR)
    subtitle_row.pack(fill="x", pady=(2, 0))
    tk.Label(
        subtitle_row,
        text=SUBTITLE_TEXT,
        bg=ROOT_BG_COLOR,
        fg=MUTED_TEXT_COLOR,
        font=(FONT_FAMILY, 10),
        anchor="w",
    ).pack(side="left")
    info_button = _make_info_icon(subtitle_row)
    info_button.pack(side="left", padx=(6, 0))
    _bind_hover_tip(info_button, CONVERT_NOTE)

    # Pack footers first (side=bottom) so the list card can't crush them.
    bottom = tk.Frame(popup, bg=ROOT_BG_COLOR, height=BUTTON_HEIGHT)
    bottom.pack(side="bottom", fill="x", padx=24, pady=(0, 22))
    bottom.pack_propagate(False)

    add_button = _make_canvas_button(
        bottom, ADD_TEXT, ADD_WIDTH, BUTTON_HEIGHT, primary=False)
    use_button = _make_canvas_button(
        bottom, USE_TEXT, PRIMARY_WIDTH, BUTTON_HEIGHT, primary=True)
    add_button.pack(side="left")
    use_button.pack(side="right")

    actions = tk.Frame(popup, bg=ROOT_BG_COLOR, height=BUTTON_HEIGHT)
    actions.pack(side="bottom", fill="x", padx=24, pady=(4, 10))
    actions.pack_propagate(False)

    preview_button = _make_canvas_button(
        actions, PREVIEW_TEXT, SECONDARY_WIDTH, BUTTON_HEIGHT, primary=False)
    rename_button = _make_canvas_button(
        actions, RENAME_TEXT, SECONDARY_WIDTH, BUTTON_HEIGHT, primary=False)
    delete_button = _make_canvas_button(
        actions, DELETE_TEXT, SECONDARY_WIDTH, BUTTON_HEIGHT, primary=False)
    preview_button.pack(side="left", padx=(0, 8))
    rename_button.pack(side="left", padx=(0, 8))
    delete_button.pack(side="left")

    card_shell = tk.Frame(popup, bg=ROOT_BG_COLOR)
    card_shell.pack(fill="both", expand=True, padx=24, pady=(12, 10))

    card = tk.Canvas(
        card_shell, bg=ROOT_BG_COLOR, highlightthickness=0, height=240)
    card.pack(fill="both", expand=True)
    create_rounded_rectangle(
        card, 0, 0, 1, 1, CORNER_RADIUS,
        fill=PANEL_COLOR, outline=CARD_BORDER_COLOR, width=1, tags="card_bg")

    inner = tk.Frame(card, bg=PANEL_COLOR)
    card.create_window(0, 0, window=inner, anchor="nw", tags="inner")

    empty_label = tk.Label(
        inner,
        text=EMPTY_TEXT,
        bg=PANEL_COLOR,
        fg=MUTED_TEXT_COLOR,
        font=(FONT_FAMILY, 12),
        wraplength=380,
        justify="center",
    )
    rows_host = tk.Frame(inner, bg=PANEL_COLOR)

    def redraw_card(_event=None):
        width = max(card.winfo_width(), 2)
        height = max(card.winfo_height(), 2)
        resize_rounded_rectangle(
            card, "card_bg", 1, 1, width - 1, height - 1, CORNER_RADIUS)
        pad = 14
        card.coords("inner", pad, pad)
        card.itemconfigure("inner", width=width - 2 * pad, height=height - 2 * pad)

    card.bind("<Configure>", redraw_card)

    def selected_path():
        return state["selected"]

    def set_row_selected(path):
        state["selected"] = path
        for row in state["rows"]:
            selected = row.path == path
            fill = darken_hex(PANEL_COLOR, 0.96) if selected else PANEL_COLOR
            accent = ACCENT_BLUE if selected else PANEL_COLOR
            row.configure(bg=fill)
            row.accent.configure(bg=accent)
            row.label.configure(
                bg=fill,
                fg=NAVY_COLOR,
                font=(FONT_FAMILY, 12, "bold" if selected else "normal"),
            )
        _set_actions_enabled(
            path is not None,
            preview_button, rename_button, delete_button, use_button,
        )

    def make_row(path):
        row = tk.Frame(rows_host, bg=PANEL_COLOR, height=ROW_HEIGHT, cursor="hand2")
        row.pack(fill="x", pady=2)
        row.pack_propagate(False)
        row.path = path

        accent = tk.Frame(row, bg=PANEL_COLOR, width=4)
        accent.pack(side="left", fill="y")
        label = tk.Label(
            row,
            text=path.name,
            bg=PANEL_COLOR,
            fg=NAVY_COLOR,
            font=(FONT_FAMILY, 12),
            anchor="w",
            padx=14,
        )
        label.pack(side="left", fill="both", expand=True)

        row.accent = accent
        row.label = label

        def select(_event=None):
            set_row_selected(path)

        def use_now(_event=None):
            set_row_selected(path)
            on_use_click()

        def on_enter(_event):
            if state["selected"] != path:
                fill = darken_hex(PANEL_COLOR, 0.97)
                row.configure(bg=fill)
                label.configure(bg=fill)

        def on_leave(_event):
            if state["selected"] != path:
                row.configure(bg=PANEL_COLOR)
                label.configure(bg=PANEL_COLOR)
                accent.configure(bg=PANEL_COLOR)

        for widget in (row, accent, label):
            widget.bind("<Button-1>", select)
            widget.bind("<Double-Button-1>", use_now)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)

        return row

    def refresh_list(prefer_name=None):
        for row in state["rows"]:
            row.destroy()
        state["rows"] = []
        paths = list_teacher_recordings()
        state["paths"] = paths

        if not paths:
            rows_host.pack_forget()
            empty_label.pack(expand=True, padx=20, pady=40)
            state["selected"] = None
            _set_actions_enabled(
                False, preview_button, rename_button, delete_button, use_button)
            return

        empty_label.pack_forget()
        rows_host.pack(fill="both", expand=True)
        prefer_path = None
        for path in paths:
            row = make_row(path)
            state["rows"].append(row)
            if prefer_name is not None and path.name == prefer_name:
                prefer_path = path
        set_row_selected(prefer_path or paths[0])

    def on_preview():
        path = selected_path()
        if path is not None:
            play_wav(path)

    def on_rename():
        path = selected_path()
        if path is None:
            return
        stop_playback()
        new_name = simpledialog.askstring(
            "Rename recording",
            "New name:",
            initialvalue=path.stem,
            parent=popup,
        )
        if new_name is None:
            return
        renamed = rename_teacher_recording(path, new_name, popup)
        if renamed is not None:
            refresh_list(prefer_name=renamed.name)

    def on_delete():
        path = selected_path()
        if path is None:
            return
        stop_playback()
        if delete_teacher_recording(path, popup):
            refresh_list()

    def on_add():
        stop_playback()
        added = add_teacher_recording(popup)
        if added is not None:
            refresh_list(prefer_name=added.name)

    def on_use_click():
        path = selected_path()
        if path is None:
            return
        stop_playback()
        # Close first, then apply on the next idle tick so the main
        # window can update after the modal grab is gone.
        chosen = path
        try:
            popup.grab_release()
        except tk.TclError:
            pass
        popup.destroy()
        root.after(0, lambda: on_use(chosen))

    def on_close():
        stop_playback()
        try:
            popup.grab_release()
        except tk.TclError:
            pass
        popup.destroy()

    bind_clickable(preview_button, lambda _e: on_preview(), PANEL_COLOR)
    bind_clickable(rename_button, lambda _e: on_rename(), PANEL_COLOR)
    bind_clickable(delete_button, lambda _e: on_delete(), PANEL_COLOR)
    bind_clickable(add_button, lambda _e: on_add(), PANEL_COLOR)
    bind_clickable(use_button, lambda _e: on_use_click(), ACCENT_BLUE)

    for button in (preview_button, rename_button, delete_button, add_button):
        button.itemconfigure("background", outline=CARD_BORDER_COLOR, width=1)

    popup.protocol("WM_DELETE_WINDOW", on_close)
    refresh_list()
    popup.wait_window()


_ICONS_DIR = PROJECT_ROOT / "icons"


def _make_info_icon(parent):
    """
    Small info icon beside the popup subtitle.

    Shows icons/info.png, and switches to icons/info_hover.png while the
    pointer is over it.
    """
    idle = tk.PhotoImage(file=str(_ICONS_DIR / "info.png"))
    hover = tk.PhotoImage(file=str(_ICONS_DIR / "info_hover.png"))
    label = tk.Label(
        parent,
        image=idle,
        bg=ROOT_BG_COLOR,
        borderwidth=0,
        highlightthickness=0,
        cursor="hand2",
    )
    # Keep PhotoImage refs on the widget so Tk doesn't garbage-collect them.
    label._info_idle = idle
    label._info_hover = hover

    def on_enter(_event=None):
        label.configure(image=hover)

    def on_leave(_event=None):
        label.configure(image=idle)

    label.bind("<Enter>", on_enter, add="+")
    label.bind("<Leave>", on_leave, add="+")
    return label


def _bind_hover_tip(widget, text):
    """Show a short tip near the widget while the pointer is over it."""
    tip = {"window": None}

    def hide(_event=None):
        window = tip["window"]
        tip["window"] = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def show(_event=None):
        hide()
        window = tk.Toplevel(widget)
        window.wm_overrideredirect(True)
        try:
            window.attributes("-topmost", True)
        except tk.TclError:
            pass
        label = tk.Label(
            window,
            text=text,
            bg=PANEL_COLOR,
            fg=NAVY_COLOR,
            font=(FONT_FAMILY, 9),
            justify="left",
            relief="solid",
            borderwidth=1,
            highlightbackground=CARD_BORDER_COLOR,
            highlightthickness=1,
            padx=10,
            pady=8,
            wraplength=280,
        )
        label.pack()
        window.update_idletasks()
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + 6
        window.geometry(f"+{x}+{y}")
        tip["window"] = window

    widget.bind("<Enter>", show, add="+")
    widget.bind("<Leave>", hide, add="+")
    widget.bind("<Destroy>", hide)


def _make_canvas_button(parent, text, width, height, primary=False):
    fill = ACCENT_BLUE if primary else PANEL_COLOR
    text_color = WHITE_COLOR if primary else NAVY_COLOR
    canvas = tk.Canvas(
        parent,
        width=width,
        height=height,
        bg=ROOT_BG_COLOR,
        highlightthickness=0,
        cursor="hand2",
    )
    create_rounded_rectangle(
        canvas, 0, 0, width, height, height * 0.28,
        fill=fill, outline="", tags="background")
    canvas.create_text(
        width / 2, height / 2,
        text=text,
        fill=text_color,
        font=(FONT_FAMILY, 11, "bold"),
        tags="label",
    )
    canvas.enabled = True
    set_canvas_fills(canvas, fill)

    def redraw(_event=None):
        w = max(canvas.winfo_width(), 2)
        h = max(canvas.winfo_height(), 2)
        resize_rounded_rectangle(
            canvas, "background", 1, 1, w - 1, h - 1, h * 0.28)
        canvas.coords("label", w / 2, h / 2)

    canvas.bind("<Configure>", redraw)
    return canvas


def _set_actions_enabled(enabled, preview_button, rename_button, delete_button, use_button):
    for button, primary in (
        (preview_button, False),
        (rename_button, False),
        (delete_button, False),
        (use_button, True),
    ):
        button.enabled = enabled
        if enabled:
            fill = ACCENT_BLUE if primary else PANEL_COLOR
            text = WHITE_COLOR if primary else NAVY_COLOR
            outline = "" if primary else CARD_BORDER_COLOR
        else:
            fill = DISABLED_FILL if primary else PANEL_COLOR
            text = WHITE_COLOR if primary else MUTED_TEXT_COLOR
            outline = "" if primary else CARD_BORDER_COLOR
        set_canvas_fills(button, fill)
        button.itemconfigure("label", fill=text)
        button.itemconfigure(
            "background",
            outline=outline,
            width=0 if primary else 1,
        )
        button.configure(cursor="hand2" if enabled else "arrow")
