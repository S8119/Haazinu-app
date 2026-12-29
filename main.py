import ctypes
import sys
import threading
import tkinter as tk

from pathlib import Path

from haazinu.audio.comparison import warm_up_pitch_tracker, clear_pitch_cache
from haazinu.audio.player import stop_playback
from haazinu.audio.recorder import RecordingState
from haazinu.audio.uploader import ensure_teacher_dir
from haazinu.ui.drawing import bind_clickable, bind_debounced_configure
from haazinu.ui.font_loader import load_bundled_hebrew_fonts
from haazinu.ui.layout import (LOGO_PLACEMENT, UPLOAD_BUTTON_PLACEMENT,
                               PASUK_DISPLAY_PLACEMENT, RECORD_BUTTON_PLACEMENT,
                               TEACHER_PLAY_BUTTON_PLACEMENT,
                               STUDENT_PLAY_BUTTON_PLACEMENT)
from haazinu.ui.logo import create_logo
from haazinu.ui.pasuk_display import create_pasuk_display
from haazinu.ui.play_button import (create_play_button, resize_play_button,
                                    redraw_play_button, set_play_button_enabled,
                                    clear_play_button, handle_play_button_click,
                                    disable_play_buttons, restore_play_buttons,
                                    bind_play_button)
from haazinu.ui.record_button import (create_record_button,
                                      handle_record_button_click,
                                      resize_record_button, redraw_record_button,
                                      OUTPUT_FILENAME, delete_student_recording)
from haazinu.ui.recordings_popup import open_recordings_popup
from haazinu.ui.theme import ROOT_BG_COLOR, NAVY_COLOR, PANEL_COLOR
from haazinu.ui.timer_label import (create_timer_label, start_timer_label,
                                    stop_timer_label)
from haazinu.ui.trop_display import (create_trop_display, place_trop_display,
                                     set_teacher_trop, update_trop_display,
                                     cancel_trop_jobs)
from haazinu.ui.upload_button import (create_upload_button,
                                      set_upload_button_filename)

ROOT_TITLE = "Ha'azinu"
ROOT_GEOMETRY = "920x680"
ROOT_MIN_WIDTH = 700
ROOT_MIN_HEIGHT = 520


def enable_windows_dpi_awareness():
    """
    Stop the app looking blurry on Windows.

    On a scaled display, Windows otherwise draws at 100% and stretches it.
    This asks for real pixel sizes instead.
    """
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


class App(tk.Tk):
    def __init__(self):
        enable_windows_dpi_awareness()
        load_bundled_hebrew_fonts()
        super().__init__()
        self.title(ROOT_TITLE)
        self.geometry(ROOT_GEOMETRY)
        self.minsize(ROOT_MIN_WIDTH, ROOT_MIN_HEIGHT)
        self.configure(bg=ROOT_BG_COLOR)

        self.recording_state = RecordingState()
        ensure_teacher_dir()
        delete_student_recording()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.logo = create_logo(self)
        self.upload_button = create_upload_button(self)
        self.pasuk_display = create_pasuk_display(self)
        self.trop_display = create_trop_display(self)
        self.record_button = create_record_button(self)
        self.teacher_play_frame = create_play_button(self, "Teacher")
        self.student_play_frame = create_play_button(self, "You")
        self.teacher_play_button = self.teacher_play_frame.play_button
        self.student_play_button = self.student_play_frame.play_button
        self.timer_label = create_timer_label(self)

        self.logo.place(**LOGO_PLACEMENT)
        self.upload_button.place(**UPLOAD_BUTTON_PLACEMENT)
        self.pasuk_display.place(**PASUK_DISPLAY_PLACEMENT)
        place_trop_display(self.trop_display)
        self.teacher_play_frame.place(**TEACHER_PLAY_BUTTON_PLACEMENT)
        self.record_button.place(**RECORD_BUTTON_PLACEMENT)
        self.student_play_frame.place(**STUDENT_PLAY_BUTTON_PLACEMENT)

        self.bind("<Configure>", self._on_resize)
        bind_debounced_configure(
            self.record_button,
            lambda _event: redraw_record_button(
                self.record_button, self.recording_state.is_recording))
        bind_debounced_configure(
            self.teacher_play_button,
            lambda _event: redraw_play_button(self.teacher_play_button))
        bind_debounced_configure(
            self.student_play_button,
            lambda _event: redraw_play_button(self.student_play_button))
        bind_clickable(self.record_button, self._on_record_click, NAVY_COLOR)
        bind_clickable(self.upload_button, self._on_upload_click, PANEL_COLOR)
        bind_play_button(self.teacher_play_frame, self._on_teacher_play_click)
        bind_play_button(self.student_play_frame, self._on_student_play_click)
        disable_play_buttons(self.teacher_play_button, self.student_play_button)

        threading.Thread(target=warm_up_pitch_tracker, daemon=True).start()

    def _on_resize(self, event):
        if event.widget is self:
            resize_record_button(self.record_button, event.height)
            resize_play_button(self.teacher_play_frame, event.height)
            resize_play_button(self.student_play_frame, event.height)

    def _on_record_click(self, event):
        stop_playback()
        handle_record_button_click(self.record_button, self.recording_state)
        if self.recording_state.is_recording:
            start_timer_label(self.timer_label)
            disable_play_buttons(
                self.teacher_play_button, self.student_play_button)
            return

        stop_timer_label(self.timer_label)
        student_path = Path(OUTPUT_FILENAME)
        if student_path.exists():
            clear_pitch_cache(student_path)
            set_play_button_enabled(
                self.student_play_button, True, student_path)
            update_trop_display(
                self.trop_display,
                self.teacher_play_button.audio_path,
                student_path)
        restore_play_buttons(
            self.teacher_play_button, self.student_play_button)

    def _on_upload_click(self, event):
        if self.recording_state.is_recording:
            return
        open_recordings_popup(self, self._use_teacher_recording)

    def _use_teacher_recording(self, dest_path):
        """Load a library recording as the active teacher take."""
        delete_student_recording()
        clear_pitch_cache()
        clear_play_button(self.student_play_button)
        set_upload_button_filename(self.upload_button, dest_path.name)
        set_play_button_enabled(self.teacher_play_button, True, dest_path)
        set_teacher_trop(self.trop_display, dest_path)

    def _on_teacher_play_click(self, event):
        handle_play_button_click(self.teacher_play_button)

    def _on_student_play_click(self, event):
        handle_play_button_click(self.student_play_button)

    def _on_close(self):
        stop_playback()
        stop_timer_label(self.timer_label)
        cancel_trop_jobs(self.trop_display)
        if self.recording_state.stream is not None:
            try:
                self.recording_state.stream.stop()
                self.recording_state.stream.close()
            except Exception:
                pass
            self.recording_state.reset()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
