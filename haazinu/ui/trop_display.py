"""
Trop stage: draw teacher/student pitch lines and a short verdict.

Pitch work runs on a background thread so upload / stop-record aren't sluggish.
Results are applied only if they still match the latest request id.
"""
import threading
import tkinter as tk

from haazinu.audio.comparison import compare_trop, load_pitch_shape
from haazinu.ui.theme import (ROOT_BG_COLOR, PANEL_COLOR, NAVY_COLOR, GOLD_COLOR,
                              MUTED_TEXT_COLOR, FONT_FAMILY, RECORDING_COLOR,
                              SUCCESS_COLOR, GUIDE_LINE_COLOR, CARD_BORDER_COLOR)
from haazinu.ui.drawing import fit_font_size, bind_debounced_configure
from haazinu.ui.layout import TROP_DISPLAY_PLACEMENT

PAD_RATIO = 0.06
TEACHER_LINE_COLOR = NAVY_COLOR
STUDENT_LINE_COLOR = GOLD_COLOR
LINE_WIDTH = 4
RIGHT_SCORE = 100
CLOSE_SCORE = 90
RIGHT_MESSAGE = "You got it right"
CLOSE_MESSAGE = "You're close"
WRONG_MESSAGE = "That's not the trop"
EMPTY_HINT = "Upload a teacher recording, or record yourself, to see the trop"
LISTENING_HINT = "Listening to the trop…"
COMPARING_HINT = "Comparing trop…"


def create_trop_display(parent):
    """Always-visible trop stage. Starts empty until a recording arrives."""
    trop_display = tk.Canvas(
        parent, bg=ROOT_BG_COLOR, highlightthickness=0)
    trop_display.create_rectangle(
        0, 0, 1, 1,
        fill=PANEL_COLOR, outline=CARD_BORDER_COLOR, width=1, tags="background")
    trop_display.create_line(
        0, 0, 1, 0, fill=GUIDE_LINE_COLOR, width=1, tags="guide")
    trop_display.create_line(
        0, 0, 1, 1, fill=TEACHER_LINE_COLOR, width=LINE_WIDTH, tags="teacher_line")
    trop_display.create_line(
        0, 0, 1, 1, fill=STUDENT_LINE_COLOR, width=LINE_WIDTH, tags="student_line")
    trop_display.create_text(
        0, 0, text="Teacher", fill=NAVY_COLOR, anchor="w", tags="teacher_label")
    trop_display.create_text(
        0, 0, text="You", fill=GOLD_COLOR, anchor="w", tags="student_label")
    trop_display.create_text(
        0, 0, text="", fill=MUTED_TEXT_COLOR, anchor="e", tags="score_label")
    trop_display.create_text(
        0, 0, text=EMPTY_HINT, fill=MUTED_TEXT_COLOR, tags="hint")

    _reset_trop_fields(trop_display)
    trop_display._job_id = 0
    # Do not name this _root — Tk widgets already use _root() as a method.
    trop_display.app = parent.winfo_toplevel()

    bind_debounced_configure(
        trop_display, lambda _event: redraw_trop_display(trop_display))
    return trop_display


def place_trop_display(trop_display):
    trop_display.place(**TROP_DISPLAY_PLACEMENT)
    redraw_trop_display(trop_display)


def clear_trop_display(trop_display):
    """Wipe the stage and cancel any in-flight analysis."""
    trop_display._job_id += 1
    _reset_trop_fields(trop_display)
    redraw_trop_display(trop_display)


def cancel_trop_jobs(trop_display):
    """Invalidate pending background results (e.g. on window close)."""
    trop_display._job_id += 1


def set_teacher_trop(trop_display, teacher_path):
    """
    Clear the student line and load the teacher trop in the background.
    Shows “Listening…” until the line is ready.
    """
    job_id = _begin_job(trop_display)
    _reset_trop_fields(trop_display)

    if teacher_path is None:
        redraw_trop_display(trop_display)
        return

    trop_display.status_hint = LISTENING_HINT
    redraw_trop_display(trop_display)

    def work():
        return {"teacher_shape": load_pitch_shape(teacher_path)}

    _run_trop_job(trop_display, job_id, work)


def update_trop_display(trop_display, teacher_path, student_path):
    """Refresh the stage from current files. Heavy work is off-thread."""
    if teacher_path is None and student_path is None:
        clear_trop_display(trop_display)
        return

    if teacher_path is not None and student_path is None:
        set_teacher_trop(trop_display, teacher_path)
        return

    job_id = _begin_job(trop_display)

    if teacher_path is None:
        _reset_trop_fields(trop_display)
        trop_display.status_hint = LISTENING_HINT
        redraw_trop_display(trop_display)

        def work_student():
            return {"student_shape": load_pitch_shape(student_path)}

        _run_trop_job(trop_display, job_id, work_student)
        return

    # Both files: keep any existing teacher line; drop old student/score.
    trop_display.student_shape = None
    trop_display.score = None
    trop_display.off_tune = None
    trop_display.status_hint = COMPARING_HINT
    redraw_trop_display(trop_display)

    def work_compare():
        comparison = compare_trop(teacher_path, student_path)
        if comparison is not None:
            return comparison
        return {
            "teacher_shape": load_pitch_shape(teacher_path),
            "student_shape": load_pitch_shape(student_path),
            "score": None,
            "off_tune": None,
        }

    _run_trop_job(trop_display, job_id, work_compare)


def _reset_trop_fields(trop_display):
    trop_display.teacher_shape = None
    trop_display.student_shape = None
    trop_display.score = None
    trop_display.off_tune = None
    trop_display.status_hint = None


def _begin_job(trop_display):
    trop_display._job_id += 1
    return trop_display._job_id


def _run_trop_job(trop_display, job_id, work):
    """Run work() on a daemon thread; apply returned field dict if still current."""

    def runner():
        result = work()

        def apply():
            if trop_display._job_id != job_id:
                return
            for key, value in result.items():
                setattr(trop_display, key, value)
            trop_display.status_hint = None
            redraw_trop_display(trop_display)

        _schedule(trop_display, apply)

    threading.Thread(target=runner, daemon=True).start()


def _schedule(trop_display, callback):
    try:
        trop_display.app.after(0, callback)
    except tk.TclError:
        pass


def trop_feedback(score):
    """Spoken verdict from the whole-line score: 100 right, 90+ close."""
    if score >= RIGHT_SCORE:
        return RIGHT_MESSAGE, SUCCESS_COLOR
    if score >= CLOSE_SCORE:
        return CLOSE_MESSAGE, GOLD_COLOR
    return WRONG_MESSAGE, RECORDING_COLOR


def _line_points(shape, left, top, width, height, lowest, highest):
    """Map 100 semitone heights to screen points. Tk joins them with straight lines."""
    span = max(highest - lowest, 1.0)
    points = []
    last = max(len(shape) - 1, 1)
    for index, value in enumerate(shape):
        x = left + (index / last) * width
        y = top + (1 - (value - lowest) / span) * height
        points.extend((x, y))
    return points


def _off_tune_runs(off_tune):
    runs = []
    run_start = None
    if off_tune is None:
        return runs
    for index, is_off in enumerate(off_tune):
        if is_off:
            if run_start is None:
                run_start = index
            continue
        if run_start is not None:
            runs.append((run_start, index - 1))
            run_start = None
    if run_start is not None:
        runs.append((run_start, len(off_tune) - 1))
    return runs


def _hide_line(trop_display, tag):
    trop_display.coords(tag, -10, -10, -10, -10)


def redraw_trop_display(trop_display):
    width = trop_display.winfo_width()
    height = trop_display.winfo_height()
    if width < 2 or height < 2:
        return

    trop_display.coords("background", 0, 0, width, height)

    pad = max(14, int(min(width, height) * PAD_RATIO))
    label_size = fit_font_size(width, height, 0.085, 0.028)
    hint_size = fit_font_size(width, height, 0.07, 0.022)

    trop_display.coords("teacher_label", pad, pad)
    trop_display.coords("student_label", pad + width * 0.16, pad)
    trop_display.coords("score_label", width - pad, pad)
    trop_display.itemconfigure(
        "teacher_label", font=(FONT_FAMILY, label_size, "bold"))
    trop_display.itemconfigure(
        "student_label", font=(FONT_FAMILY, label_size, "bold"))
    trop_display.itemconfigure("score_label", font=(FONT_FAMILY, label_size))

    has_teacher = trop_display.teacher_shape is not None
    has_student = trop_display.student_shape is not None
    status_hint = trop_display.status_hint

    trop_display.itemconfigure(
        "teacher_label", state="normal" if has_teacher else "hidden")
    trop_display.itemconfigure(
        "student_label", state="normal" if has_student else "hidden")

    if trop_display.score is not None and status_hint is None:
        message, color = trop_feedback(trop_display.score)
        trop_display.itemconfigure("score_label", text=message, fill=color)
    elif status_hint is not None:
        trop_display.itemconfigure(
            "score_label", text=status_hint, fill=MUTED_TEXT_COLOR)
    else:
        trop_display.itemconfigure("score_label", text="")

    plot_top = pad * 2.6
    plot_left = pad
    plot_width = width - 2 * pad
    plot_height = height - plot_top - pad
    mid_y = plot_top + plot_height / 2
    trop_display.coords("guide", plot_left, mid_y, plot_left + plot_width, mid_y)

    trop_display.delete("miss")
    _hide_line(trop_display, "teacher_line")
    _hide_line(trop_display, "student_line")

    if not has_teacher and not has_student:
        hint_text = status_hint if status_hint is not None else EMPTY_HINT
        trop_display.itemconfigure(
            "hint", state="normal", text=hint_text, font=(FONT_FAMILY, hint_size))
        trop_display.coords("hint", width / 2, height / 2)
        return

    trop_display.itemconfigure("hint", state="hidden")
    if plot_width < 2 or plot_height < 2:
        return

    shapes = []
    if has_teacher:
        shapes.append(trop_display.teacher_shape)
    if has_student:
        shapes.append(trop_display.student_shape)
    lowest = min(float(shape.min()) for shape in shapes)
    highest = max(float(shape.max()) for shape in shapes)
    lowest = min(lowest, -1.0)
    highest = max(highest, 1.0)

    if has_teacher:
        trop_display.coords(
            "teacher_line",
            *_line_points(
                trop_display.teacher_shape,
                plot_left, plot_top, plot_width, plot_height,
                lowest, highest))
    if has_student:
        student_points = _line_points(
            trop_display.student_shape,
            plot_left, plot_top, plot_width, plot_height,
            lowest, highest)
        trop_display.coords("student_line", *student_points)
        for start, end in _off_tune_runs(trop_display.off_tune):
            left = max(0, start - 1)
            right = min(len(trop_display.student_shape) - 1, end + 1)
            segment = student_points[2 * left:2 * right + 2]
            if len(segment) >= 4:
                trop_display.create_line(
                    *segment,
                    fill=RECORDING_COLOR,
                    width=LINE_WIDTH + 1,
                    tags="miss")
