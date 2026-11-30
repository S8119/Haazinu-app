"""
Teacher recordings library: WAV files kept under teacher/ next to the app.
"""
from pathlib import Path
from tkinter import filedialog, messagebox

TEACHER_DIR = Path(__file__).resolve().parent / "teacher"
WAV_EXTENSION = ".wav"


def ensure_teacher_dir():
    TEACHER_DIR.mkdir(exist_ok=True)
    return TEACHER_DIR


def list_teacher_recordings():
    """Sorted list of WAV paths in the teacher library."""
    ensure_teacher_dir()
    return sorted(TEACHER_DIR.glob(f"*{WAV_EXTENSION}"), key=lambda p: p.name.lower())


def _is_wav(path):
    return Path(path).suffix.lower() == WAV_EXTENSION


def _safe_wav_name(name):
    """Return a .wav basename, or None if the name is empty / unsafe."""
    name = Path(str(name).strip()).name
    if not name or name in {".", ".."}:
        return None
    if Path(name).suffix.lower() != WAV_EXTENSION:
        name = f"{name}{WAV_EXTENSION}"
    # Block path tricks after forcing a basename.
    if Path(name).name != name:
        return None
    return name


def add_teacher_recording(parent):
    """
    File picker → copy into teacher/ under the original name.
    Asks before overwriting a duplicate. Returns the dest Path, or None.
    """
    window = parent.winfo_toplevel()
    chosen = filedialog.askopenfilename(
        parent=window,
        title="Add teacher recording",
        filetypes=[("WAV audio", "*.wav")],
    )
    if not chosen:
        return None

    source_path = Path(chosen)
    if not _is_wav(source_path):
        messagebox.showerror(
            "Unsupported file",
            "Please choose a .wav file.",
            parent=window,
        )
        return None

    ensure_teacher_dir()
    dest_path = TEACHER_DIR / source_path.name

    if source_path.resolve() == dest_path.resolve():
        return dest_path

    if dest_path.exists():
        replace = messagebox.askyesno(
            "Replace file?",
            f"This file already exists here:\n{dest_path.name}\n\n"
            "Do you want to replace it?",
            parent=window,
        )
        if not replace:
            return None
        dest_path.unlink(missing_ok=True)

    try:
        source_path.copy(dest_path)
    except OSError as error:
        messagebox.showerror(
            "Add recording failed",
            f"Could not copy the file:\n{error}",
            parent=window,
        )
        return None
    return dest_path


def rename_teacher_recording(path, new_name, parent):
    """
    Rename a library file. Asks before replacing an existing name.
    Returns the new Path, or None if cancelled / failed.
    """
    window = parent.winfo_toplevel()
    path = Path(path)
    safe_name = _safe_wav_name(new_name)
    if safe_name is None:
        messagebox.showerror(
            "Invalid name",
            "Please enter a valid file name.",
            parent=window,
        )
        return None

    dest_path = TEACHER_DIR / safe_name
    if dest_path.resolve() == path.resolve():
        return path

    if dest_path.exists():
        replace = messagebox.askyesno(
            "Replace file?",
            f"This file already exists here:\n{dest_path.name}\n\n"
            "Do you want to replace it?",
            parent=window,
        )
        if not replace:
            return None
        dest_path.unlink(missing_ok=True)

    try:
        path.rename(dest_path)
    except OSError as error:
        messagebox.showerror(
            "Rename failed",
            f"Could not rename the file:\n{error}",
            parent=window,
        )
        return None
    return dest_path


def delete_teacher_recording(path, parent):
    """Delete one library file after confirm. Returns True if deleted."""
    window = parent.winfo_toplevel()
    path = Path(path)
    confirm = messagebox.askyesno(
        "Delete recording?",
        f"Delete this recording?\n{path.name}",
        parent=window,
    )
    if not confirm:
        return False
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        messagebox.showerror(
            "Delete failed",
            f"Could not delete the file:\n{error}",
            parent=window,
        )
        return False
    return True


# Kept for tests / reset tools — not called on normal app startup.
def delete_teacher_recordings():
    if TEACHER_DIR.exists():
        for path in TEACHER_DIR.glob(f"*{WAV_EXTENSION}"):
            path.unlink(missing_ok=True)
