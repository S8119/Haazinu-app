"""
Teacher recordings library: WAV files kept under teacher/ next to the app.

Incoming files may be WAV, MP3, M4A/AAC, or OGG/Opus. They are converted to
one internal WAV format on add.
"""
from pathlib import Path
from tkinter import filedialog, messagebox

from haazinu.audio.convert import (
    SUPPORTED_EXTENSIONS,
    WAV_EXTENSION,
    AudioConvertError,
    convert_to_wav,
    supported_extension,
)
from haazinu.paths import PROJECT_ROOT

TEACHER_DIR = PROJECT_ROOT / "teacher"

_FILETYPES = [
    ("Audio files", "*.wav *.mp3 *.m4a *.aac *.ogg *.opus"),
    ("WAV", "*.wav"),
    ("MP3", "*.mp3"),
    ("M4A / AAC", "*.m4a *.aac"),
    ("OGG / Opus", "*.ogg *.opus"),
    ("All files", "*.*"),
]


def ensure_teacher_dir():
    TEACHER_DIR.mkdir(exist_ok=True)
    return TEACHER_DIR


def list_teacher_recordings():
    """Sorted list of WAV paths in the teacher library."""
    ensure_teacher_dir()
    return sorted(
        TEACHER_DIR.glob(f"*{WAV_EXTENSION}"),
        key=lambda path: path.name.lower(),
    )


def _safe_wav_name(name):
    """Return a .wav basename, or None if the name is empty / unsafe."""
    name = Path(str(name).strip()).name
    if not name or name in {".", ".."}:
        return None
    if Path(name).suffix.lower() != WAV_EXTENSION:
        name = f"{name}{WAV_EXTENSION}"
    if Path(name).name != name:
        return None
    return name


def add_teacher_recording(parent):
    """
    File picker → convert to WAV in teacher/ under the original stem name.
    Asks before overwriting a duplicate. Returns the dest Path, or None.
    """
    window = parent.winfo_toplevel()
    chosen = filedialog.askopenfilename(
        parent=window,
        title="Add teacher recording",
        filetypes=_FILETYPES,
    )
    if not chosen:
        return None

    source_path = Path(chosen)
    if not supported_extension(source_path):
        allowed = ", ".join(SUPPORTED_EXTENSIONS)
        messagebox.showerror(
            "Unsupported file",
            f"Please choose one of these audio types:\n{allowed}",
            parent=window,
        )
        return None

    ensure_teacher_dir()
    dest_path = TEACHER_DIR / f"{source_path.stem}{WAV_EXTENSION}"

    # Same file already in the library as WAV — nothing to do.
    if (
        source_path.resolve() == dest_path.resolve()
        and source_path.suffix.lower() == WAV_EXTENSION
    ):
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
        convert_to_wav(source_path, dest_path)
    except AudioConvertError as error:
        messagebox.showerror(
            "Couldn't add recording",
            str(error),
            parent=window,
        )
        return None
    except OSError as error:
        messagebox.showerror(
            "Couldn't add recording",
            "Something went wrong while saving that file. Please try again.",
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


def delete_teacher_recordings():
    """Wipe the library (tests / reset only — not used on normal startup)."""
    if TEACHER_DIR.exists():
        for path in TEACHER_DIR.glob(f"*{WAV_EXTENSION}"):
            path.unlink(missing_ok=True)
