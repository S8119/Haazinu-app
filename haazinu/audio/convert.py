"""
Normalize teacher audio into one internal format: 16-bit mono PCM WAV.

WAV files are handled in Python (no extra tool). Other formats need FFmpeg
as a separate program (bin/ffmpeg or on PATH).
"""
import shutil
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from haazinu.paths import PROJECT_ROOT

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

_BIN_DIR = PROJECT_ROOT / "bin"

_MISSING_CONVERTER_MESSAGE = (
    "This recording isn't a WAV file, and this computer isn't set up to "
    "convert other audio types yet.\n\n"
    "Please choose a .wav file, or export/save the recording as WAV and "
    "try again."
)

_CONVERT_FAILED_MESSAGE = (
    "Couldn't convert this recording.\n\n"
    "Try a different file, or save it as a .wav and add that instead."
)


class AudioConvertError(Exception):
    """Raised when conversion is unavailable or fails."""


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
    dest_wav_path.parent.mkdir(parents=True, exist_ok=True)

    if source_path.suffix.lower() == WAV_EXTENSION:
        _write_normalized_wav_from_samples(source_path, dest_wav_path)
        return dest_wav_path

    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        raise AudioConvertError(_MISSING_CONVERTER_MESSAGE)

    _convert_with_ffmpeg(ffmpeg, source_path, dest_wav_path)
    return dest_wav_path


def _write_normalized_wav_from_samples(source_path, dest_wav_path):
    """Load with librosa and write mono 16-bit PCM WAV (no FFmpeg)."""
    try:
        audio, _sr = librosa.load(
            str(source_path),
            sr=TARGET_SAMPLE_RATE,
            mono=True,
        )
    except Exception as error:
        raise AudioConvertError(_CONVERT_FAILED_MESSAGE) from error

    temp_path = dest_wav_path.with_suffix(".converting.wav")
    try:
        sf.write(
            str(temp_path),
            np.asarray(audio, dtype=np.float32),
            TARGET_SAMPLE_RATE,
            subtype="PCM_16",
        )
        temp_path.replace(dest_wav_path)
    except Exception as error:
        temp_path.unlink(missing_ok=True)
        raise AudioConvertError(_CONVERT_FAILED_MESSAGE) from error


def _convert_with_ffmpeg(ffmpeg, source_path, dest_wav_path):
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
        # Decode as UTF-8 so Hebrew and other languages in the filename or
        # FFmpeg log do not crash. Replace any leftover undecodable bytes.
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as error:
        temp_path.unlink(missing_ok=True)
        raise AudioConvertError(_CONVERT_FAILED_MESSAGE) from error

    if completed.returncode != 0 or not temp_path.exists():
        temp_path.unlink(missing_ok=True)
        raise AudioConvertError(_CONVERT_FAILED_MESSAGE)

    temp_path.replace(dest_wav_path)
