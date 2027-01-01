"""
Trop comparison: turn each recording into a pitch line, then compare shapes.

This checks the melody contour. It does not name trop marks or turn speech
into words.

Pipeline:
1. Load the WAV as mono audio at 16 kHz.
2. Estimate pitch with pYIN (librosa.pyin): one Hz value per short slice.
3. Convert voiced pitches to semitones from that voice's median pitch.
4. Trim end silence, fill short gaps, smooth, and resample to 100 points.
5. Line the student up to the teacher with DTW, then match leftover key.
6. Score the two 100-point lines with Pearson correlation.
7. Mark stretches more than 2.5 semitones apart as off-tune.

Terms:
- Hz: vocal-cord cycles per second (higher = higher note).
- Semitone: one piano key. Converting Hz → semitones lets a low voice and a
  high voice still match the same up-down tune.
"""
from pathlib import Path
from threading import Lock

import librosa
import numpy

COMPARISON_POINTS = 100  # Each trop line is 100 semitone heights.
MIN_VOICED_FRAMES = 8  # Too little pitch → no comparison.
SEMITONES_PER_OCTAVE = 12.0
SMOOTH_WIDTH = 13  # Moving-average width, in pitch frames.
ALIGN_BAND = 0.30  # Sakoe-Chiba band: about 30% of the line.
FULL_MATCH_CORRELATION = 0.75  # Correlation that maps to score 100.
CHANCE_CORRELATION = 0.50  # Correlation that maps to score 0.
OFF_TUNE_SEMITONES = 2.5  # Farther than this is a local miss (for red line highlight).
MIN_OFF_TUNE_POINTS = 3  # A miss must last this many of the 100 points.

MIN_PITCH_HZ = 70
MAX_PITCH_HZ = 500
# 16 kHz is enough for voice. A shorter frame and hop keep short trop
# gestures instead of blurring them into the neighboring notes.
PITCH_SAMPLE_RATE = 16000
PITCH_FRAME_LENGTH = 1024
PITCH_HOP_LENGTH = 256
PITCH_N_THRESHOLDS = 100

# Saved trop lines, keyed by file path.
# Each entry stores the file's path, last-modified time, and size, plus the
# 100-point shape (or None if the clip had too little pitch). If the same
# file is opened again and those three values still match, the saved shape
# is reused instead of running pitch tracking again.
_SHAPE_CACHE = {}
# The trop display analyzes audio on a background thread, and the window
# can also clear the cache. This lock lets only one of those touch the
# cache at a time.
_SHAPE_CACHE_LOCK = Lock()
# pYIN prepares some of its math the first time it runs. If two analyses
# start together, both try that first-time setup and a warning is printed.
# This lock lets only one pitch estimate run at a time.
_PITCH_LOCK = Lock()


def load_mono_wav(path, sample_rate=None):
    """Reads a WAV as mono samples, optionally resampling."""
    audio, loaded_rate = librosa.load(
        str(Path(path)), sr=sample_rate, mono=True)
    return audio, loaded_rate


def estimate_pitch_hz(audio, sample_rate):
    """
    Guess pitch (Hz) for the whole recording. pYIN slices it internally.
    Unvoiced / silent frames are NaN. voiced_prob is unused.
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
    """Moving average: each point becomes the mean of nearby points."""
    if width < 2 or len(values) == 0:
        return numpy.asarray(values, dtype=numpy.float64)
    kernel = numpy.ones(width) / width
    return numpy.convolve(values, kernel, mode="same")


def pitch_shape(audio, sample_rate):
    """
    One trop line of COMPARISON_POINTS semitone values, or None if too quiet.

    Each point is a pitch height in semitones, not one point per piano key.
    The 100 points are even samples from the first voiced slice to the last.
    """
    pitch_hz = estimate_pitch_hz(audio, sample_rate)
    voiced_mask = numpy.isfinite(pitch_hz) & (pitch_hz > 0)
    voiced = pitch_hz[voiced_mask]
    if voiced.size < MIN_VOICED_FRAMES:
        return None

    # 12 * log2(pitch / median) → semitones from this voice's middle note.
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
    """Change from one point to the next: rise, fall, or hold."""
    return numpy.diff(shape, prepend=shape[0])


def _align_student(teacher_shape, student_shape):
    """
    Line student trop gestures up to the teacher's timeline.

    DTW pairs points so a slower or faster stretch can still match. It uses
    motion, not raw height. The Sakoe-Chiba band keeps pairings near the
    same place in the pasuk. If several student points land on one teacher
    point, their heights are averaged.
    """
    teacher_motion = _motion(teacher_shape)
    student_motion = _motion(student_shape)
    cost, path = librosa.sequence.dtw(
        teacher_motion[None, :],
        student_motion[None, :],
        metric="euclidean",
        global_constraints=True,
        band_rad=ALIGN_BAND,
    )
    # No finite path inside the band: try DTW again with no band.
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
    """
    Pearson correlation of the two 100-point semitone lines.
    Uses every paired point, then returns one number from -1 to 1.
    """
    teacher = teacher_shape - numpy.mean(teacher_shape)
    student = student_shape - numpy.mean(student_shape)
    denom = numpy.linalg.norm(teacher) * numpy.linalg.norm(student)
    if denom == 0:
        return 0.0
    return float(numpy.dot(teacher, student) / denom)


def _match_key(teacher_shape, student_shape):
    """Shift the whole student line by the median leftover height gap."""
    offset = float(numpy.median(student_shape - teacher_shape))
    return student_shape - offset


def _off_tune_mask(teacher_shape, student_shape):
    """True where the student stays more than 2.5 semitones off for 3+ points.
    This determines which sections of the line will be drawn in red."""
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
    """Map correlation onto 0–100: 0.50 → 0, 0.75 → 100."""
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

    # Time first, then leftover key. Score and off-tune marks use this pair.
    aligned_student = _match_key(
        teacher_shape, _align_student(teacher_shape, student_shape))
    return {
        "teacher_shape": teacher_shape,
        "student_shape": aligned_student,
        "score": trop_score(teacher_shape, aligned_student),
        "off_tune": _off_tune_mask(teacher_shape, aligned_student),
    }
