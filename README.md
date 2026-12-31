### Ha'azinu: Listen, Lein, Learn

Ha'azinu helps users practice leining with the correct trop
(cantillation). It is designed especially for Orthodox Jewish
boys learning to read their bar mitzvah parshah.

The app takes a recording of a teacher reading a pasuk, records the student
reading the same pasuk, and compares the student's trop to the teacher's. It
then shows the two pitch lines and gives simple feedback on whether the trop
matches.

This project is released under the [MIT License](LICENSE).

### Screenshots

![The app telling the user that he has read correctly.](Screenshots/Ha'azinuScreenshot.png)

### Teacher audio formats

When you add a teacher recording, these types are accepted and converted to a
standard `.wav` file stored under `teacher/`:

WAV, MP3, M4A/AAC, OGG/Opus.

WAV files work on their own. Other formats need [FFmpeg](https://ffmpeg.org/)
on your PATH, or at `bin/ffmpeg.exe` (Windows) / `bin/ffmpeg` (macOS / Linux).

### Third-party notices

- **FFmpeg** — Used as a separate program to convert teacher audio to WAV,
  under the [LGPLv2.1+](https://ffmpeg.org/legal.html).
- **Frank Ruhl Libre** — Bundled Hebrew font under the SIL Open Font License
  (see `fonts/`).
- **librosa** 1.0.0 — ISC License. Used to load audio, estimate pitch with
  pYIN, and align trop lines with DTW, including librosa’s Sakoe–Chiba band.
- **NumPy** 2.5.3 — BSD-3-Clause. Used for array math on recordings and
  trop lines.
- **sounddevice** 0.5.6 — MIT License. Used to record and play audio.
- **SoundFile** 0.14.0 — BSD 3-Clause License. Used to save normalized
  teacher WAV files. Also installed as a librosa dependency.
- **Pillow** 13.0.0 — MIT-CMU License. Used to load and scale the logo.

More detail: [`third_party/README.md`](third_party/README.md).

### Links

- [Python](https://www.python.org/)
- [Tkinter](https://docs.python.org/3/library/tkinter.html)
- [NumPy](https://numpy.org/)
- [sounddevice](https://python-sounddevice.readthedocs.io/)
- [SoundFile](https://python-soundfile.readthedocs.io/)
- [Pillow](https://python-pillow.org/)
- [librosa](https://librosa.org/) (pitch tracking with [pYIN](https://librosa.org/doc/latest/api/generated/librosa.pyin.html) and alignment with [DTW](https://librosa.org/doc/latest/api/generated/librosa.sequence.dtw.html))
- [FFmpeg](https://ffmpeg.org/)
