import wave

import numpy
import sounddevice

SAMPLE_RATE = 44100
CHANNELS = 1
SAMPLE_WIDTH_BYTES = 2
MAX_INT16_VALUE = numpy.iinfo(numpy.int16).max


class RecordingState:
    """Single source of truth for whether the mic is open."""

    def __init__(self):
        self.is_recording = False
        self.stream = None
        self.recording_frames = []

    def reset(self):
        self.is_recording = False
        self.stream = None
        self.recording_frames = []


def start_recording(state):
    """Open the mic and append chunks into state.recording_frames."""
    state.recording_frames = []

    def audio_callback(indata, _frames, _time, _status):
        state.recording_frames.append(indata.copy())

    state.stream = sounddevice.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        callback=audio_callback,
    )
    state.stream.start()
    state.is_recording = True


def stop_recording(state, output_filename):
    """
    Close the mic and write the WAV. Returns True if a file was saved.
    Always leaves state idle afterward.
    """
    if not state.is_recording or state.stream is None:
        state.reset()
        return False

    state.stream.stop()
    state.stream.close()
    frames = state.recording_frames
    state.reset()

    if not frames:
        return False

    audio_data = numpy.concatenate(frames, axis=0)
    _save_to_wav(audio_data, output_filename)
    return True


def _save_to_wav(audio_data, output_filename):
    audio_int16 = numpy.int16(
        numpy.clip(audio_data, -1.0, 1.0) * MAX_INT16_VALUE
    )
    with wave.open(output_filename, "wb") as wave_file:
        wave_file.setnchannels(CHANNELS)
        wave_file.setsampwidth(SAMPLE_WIDTH_BYTES)
        wave_file.setframerate(SAMPLE_RATE)
        wave_file.writeframes(audio_int16.tobytes())
