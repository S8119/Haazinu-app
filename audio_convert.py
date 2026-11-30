"""
Normalize teacher audio into one internal format: 16-bit mono PCM WAV.

Uses FFmpeg as a separate process (not linked into the app).

Lookup order:
1. bin/ffmpeg(.exe) next to the project (preferred for releases)
2. ffmpeg on the system PATH
"""
import shutil
import subprocess
import sys
from pathlib import Path

# Formats we accept when adding a teacher recording.
SUPPORTED_EXTENSIONS = (
    ".wav",
    ".mp3",
    ".m4a",
    ".aac",
    ".ogg",
    ".opus",
)

WAV_EXTENSION = ".wav"
TARGET_SAMPLE_RATE = 44100
TARGET_CHANNELS = 1

_BIN_DIR = Path(__file__).resolve().parent / "bin"


class AudioConvertError(Exception):
    """Raised when FFmpeg is missing or conversion fails."""


def supported_extension(path):
    return Path(path).suffix.lower() in SUPPORTED_EXTENSIONS


def find_ffmpeg():
    """Return path to an FFmpeg executable, or None."""
    local_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    local = _BIN_DIR / local_name
    if local.exists():
        return str(local)

    return shutil.which("ffmpeg")


def convert_to_wav(source_path, dest_wav_path):
    """
    Convert source audio to 16-bit mono WAV at TARGET_SAMPLE_RATE.
    Overwrites dest_wav_path if it already exists.
    """
    source_path = Path(source_path)
    dest_wav_path = Path(dest_wav_path)
    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        raise AudioConvertError(
            "FFmpeg was not found. Install FFmpeg and make sure it is on your "
            "PATH, or place the executable at bin/ffmpeg.exe "
            "(see bin/README.txt)."
        )

    dest_wav_path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temp name first so a failed convert does not clobber dest.
    temp_path = dest_wav_path.with_suffix(".converting.wav")
    command = [
        ffmpeg,
        "-y",
        "-i", str(source_path),
        "-vn",
        "-ac", str(TARGET_CHANNELS),
        "-ar", str(TARGET_SAMPLE_RATE),
        "-c:a", "pcm_s16le",
        str(temp_path),
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        raise AudioConvertError(f"Could not run FFmpeg:\n{error}") from error

    if completed.returncode != 0 or not temp_path.exists():
        temp_path.unlink(missing_ok=True)
        detail = (completed.stderr or completed.stdout or "").strip()
        if len(detail) > 400:
            detail = detail[-400:]
        raise AudioConvertError(
            "Could not convert this file to WAV."
            + (f"\n\n{detail}" if detail else "")
        )

    temp_path.replace(dest_wav_path)
    return dest_wav_path
