"""
Trop comparison: measure how the voice goes up and down, then compare shapes.

Terms:
- Hz: vocal-cord cycles per second (higher = higher note).
- Semitone: one piano key. Converting Hz → semitones lets a low voice and a
  high voice still match the same up-down tune.
"""
from pathlib import Path
from threading import Lock

import librosa
import numpy

COMPARISON_POINTS = 100
MIN_VOICED_FRAMES = 8
SEMITONES_PER_OCTAVE = 12.0
SMOOTH_WIDTH = 13
ALIGN_BAND = 0.30
FULL_MATCH_CORRELATION = 0.75
CHANCE_CORRELATION = 0.50
OFF_TUNE_SEMITONES = 2.5
MIN_OFF_TUNE_POINTS = 3

MIN_PITCH_HZ = 70
MAX_PITCH_HZ = 500
# 16 kHz is enough for voice. A shorter frame and hop keep short trop
# gestures instead of blurring them into the neighboring notes.
PITCH_SAMPLE_RATE = 16000
PITCH_FRAME_LENGTH = 1024
PITCH_HOP_LENGTH = 256
PITCH_N_THRESHOLDS = 100

# path -> ((resolved, mtime_ns, size), shape-or-None)
_SHAPE_CACHE = {}
_SHAPE_CACHE_LOCK = Lock()
# pyin compiles a Numba function the first time it runs. Two overlapping
# calls both try to compile it and Numba prints a warning. One at a time.
_PITCH_LOCK = Lock()


def load_mono_wav(path, sample_rate=None):
    """Reads a WAV as mono samples, optionally resampling."""
    audio, loaded_rate = librosa.load(
        str(Path(path)), sr=sample_rate, mono=True)
    return audio, loaded_rate


def estimate_pitch_hz(audio, sample_rate):
    """
    Guess pitch (Hz) per short slice. Unvoiced / silent frames are NaN.
    """
    with _PITCH_LOCK:
        pitch_hz, voiced_flag, _voiced_prob = librosa.pyin(
            audio,
            fmin=MIN_PITCH_HZ,
            fmax=MAX_PITCH_HZ,
            sr=sample_rate,
            frame_length=PITCH_FRAME_LENGTH,
            hop_length=PITCH_HOP_LENGTH,
            n_thresholds=PITCH_N_THRESHOLDS,
        )
    if voiced_flag is not None:
        pitch_hz = numpy.where(voiced_flag, pitch_hz, numpy.nan)
    return numpy.asarray(pitch_hz, dtype=numpy.float64)


def _smooth(values, width):
    if width < 2 or len(values) == 0:
        return numpy.asarray(values, dtype=numpy.float64)
    kernel = numpy.ones(width) / width
    return numpy.convolve(values, kernel, mode="same")


def pitch_shape(audio, sample_rate):
    """
    One trop line of COMPARISON_POINTS semitone values, or None if too quiet.
    """
    pitch_hz = estimate_pitch_hz(audio, sample_rate)
    voiced_mask = numpy.isfinite(pitch_hz) & (pitch_hz > 0)
    voiced = pitch_hz[voiced_mask]
    if voiced.size < MIN_VOICED_FRAMES:
        return None

    median_hz = numpy.median(voiced)
    semitones = numpy.full(pitch_hz.shape, numpy.nan)
    semitones[voiced_mask] = (
        SEMITONES_PER_OCTAVE * numpy.log2(voiced / median_hz)
    )
    voiced_indices = numpy.flatnonzero(voiced_mask)
    sung = semitones[voiced_indices[0]:voiced_indices[-1] + 1]
    sung_voiced = numpy.isfinite(sung)
    filled = numpy.interp(
        numpy.arange(len(sung)),
        numpy.flatnonzero(sung_voiced),
        sung[sung_voiced],
    )
    filled = _smooth(filled, SMOOTH_WIDTH)
    sample_at = numpy.linspace(0, len(filled) - 1, COMPARISON_POINTS)
    return numpy.interp(sample_at, numpy.arange(len(filled)), filled)


def _motion(shape):
    return numpy.diff(shape, prepend=shape[0])


def _align_student(teacher_shape, student_shape):
    """Line student trop gestures up to the teacher's timeline (DTW on motion)."""
    teacher_motion = _motion(teacher_shape)
    student_motion = _motion(student_shape)
    cost, path = librosa.sequence.dtw(
        teacher_motion[None, :],
        student_motion[None, :],
        metric="euclidean",
        global_constraints=True,
        band_rad=ALIGN_BAND,
    )
    if not numpy.isfinite(cost[-1, -1]):
        _cost, path = librosa.sequence.dtw(
            teacher_motion[None, :],
            student_motion[None, :],
            metric="euclidean",
        )

    warped = numpy.full(len(teacher_shape), numpy.nan)
    counts = numpy.zeros(len(teacher_shape))
    for teacher_index, student_index in path:
        if numpy.isnan(warped[teacher_index]):
            warped[teacher_index] = student_shape[student_index]
            counts[teacher_index] = 1.0
        else:
            warped[teacher_index] += student_shape[student_index]
            counts[teacher_index] += 1.0

    known = counts > 0
    if known.any():
        warped[known] = warped[known] / counts[known]
        return numpy.interp(
            numpy.arange(len(teacher_shape)),
            numpy.flatnonzero(known),
            warped[known],
        )
    return numpy.asarray(student_shape, dtype=numpy.float64)


def _corr(teacher_shape, student_shape):
    teacher = teacher_shape - numpy.mean(teacher_shape)
    student = student_shape - numpy.mean(student_shape)
    denom = numpy.linalg.norm(teacher) * numpy.linalg.norm(student)
    if denom == 0:
        return 0.0
    return float(numpy.dot(teacher, student) / denom)


def _match_key(teacher_shape, student_shape):
    offset = float(numpy.median(student_shape - teacher_shape))
    return student_shape - offset


def _off_tune_mask(teacher_shape, student_shape):
    far = numpy.abs(student_shape - teacher_shape) > OFF_TUNE_SEMITONES
    mask = numpy.zeros(len(far), dtype=bool)
    run_start = None
    for index, is_far in enumerate(far):
        if is_far:
            if run_start is None:
                run_start = index
            continue
        if run_start is not None and (index - run_start) >= MIN_OFF_TUNE_POINTS:
            mask[run_start:index] = True
        run_start = None
    if run_start is not None and (len(far) - run_start) >= MIN_OFF_TUNE_POINTS:
        mask[run_start:] = True
    return mask


def trop_score(teacher_shape, student_shape):
    agreement = _corr(teacher_shape, student_shape)
    usable = FULL_MATCH_CORRELATION - CHANCE_CORRELATION
    if usable <= 0:
        return 0.0
    percent = 100.0 * (agreement - CHANCE_CORRELATION) / usable
    return max(0.0, min(100.0, percent))


def load_pitch_shape(path):
    """
    WAV → trop shape (or None). Cached by path + mtime + size so the same
    file is not re-analyzed. Safe to call from UI and worker threads.
    """
    path = Path(path)
    if not path.exists():
        return None

    resolved = str(path.resolve())
    stat = path.stat()
    cache_key = (resolved, stat.st_mtime_ns, stat.st_size)
    with _SHAPE_CACHE_LOCK:
        cached = _SHAPE_CACHE.get(resolved)
        if cached is not None and cached[0] == cache_key:
            return cached[1]

    audio, sample_rate = load_mono_wav(path, sample_rate=PITCH_SAMPLE_RATE)
    shape = pitch_shape(audio, sample_rate)
    with _SHAPE_CACHE_LOCK:
        _SHAPE_CACHE[resolved] = (cache_key, shape)
    return shape


def clear_pitch_cache(path=None):
    """Drop one file from the cache, or the whole cache."""
    with _SHAPE_CACHE_LOCK:
        if path is None:
            _SHAPE_CACHE.clear()
            return
        resolved = str(Path(path).resolve())
        _SHAPE_CACHE.pop(resolved, None)


def warm_up_pitch_tracker():
    """One tiny pyin pass so the first real analysis is not a cold start."""
    seconds = 0.25
    tone = 0.1 * numpy.sin(
        2 * numpy.pi * 180 * numpy.arange(int(PITCH_SAMPLE_RATE * seconds))
        / PITCH_SAMPLE_RATE
    ).astype(numpy.float32)
    estimate_pitch_hz(tone, PITCH_SAMPLE_RATE)


def compare_trop(teacher_path, student_path):
    """
    Compare two recordings. Returns shapes + score + off-tune mask, or None
    if either clip has too little voiced audio. Student shape is already
    lined up in time and key for drawing.
    """
    teacher_shape = load_pitch_shape(teacher_path)
    student_shape = load_pitch_shape(student_path)
    if teacher_shape is None or student_shape is None:
        return None

    aligned_student = _match_key(
        teacher_shape, _align_student(teacher_shape, student_shape))
    return {
        "teacher_shape": teacher_shape,
        "student_shape": aligned_student,
        "score": trop_score(teacher_shape, aligned_student),
        "off_tune": _off_tune_mask(teacher_shape, aligned_student),
    }
