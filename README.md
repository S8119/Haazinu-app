### Learn to Lein App

Learn to Lein helps users practice leining with the correct trop
(cantillation). It is designed especially for Orthodox Jewish
boys learning to read their bar mitzvah parshah.

The app takes a recording of a teacher reading a pasuk, records the student
reading the same pasuk, and compares the student's trop to the teacher's. It
then shows the two pitch lines and gives simple feedback on whether the trop
matches.

This project is released under the [MIT License](LICENSE).

### Screenshots

![The app telling the user that he has read correctly.](LearnToLeinScreenshot.png)

### Teacher audio formats

When you add a teacher recording, these types are accepted and converted to a
standard `.wav` file stored under `teacher/`:

WAV, MP3, M4A/AAC, OGG/Opus.

Conversion uses [FFmpeg](https://ffmpeg.org/) as a separate program. Install
FFmpeg and put it on your PATH, or place the executable at `bin/ffmpeg.exe`
(Windows) or `bin/ffmpeg` (macOS / Linux).

### Third-party notices

- **FFmpeg** — Used as a separate program to convert teacher audio to WAV,
  under the [LGPLv2.1+](https://ffmpeg.org/legal.html).
- **Frank Ruhl Libre** — Bundled Hebrew font under the SIL Open Font License
  (see `fonts/`).

More detail: [`third_party/README.md`](third_party/README.md).

### Links

- [Python](https://www.python.org/)
- [Tkinter](https://docs.python.org/3/library/tkinter.html)
- [NumPy](https://numpy.org/)
- [sounddevice](https://python-sounddevice.readthedocs.io/)
- [librosa](https://librosa.org/) (pitch tracking with [pyin](https://librosa.org/doc/latest/generated/librosa.pyin.html) and alignment with [DTW](https://librosa.org/doc/latest/generated/librosa.sequence.dtw.html))
- [FFmpeg](https://ffmpeg.org/) ([legal / LGPL](https://ffmpeg.org/legal.html))
- [Frank Ruhl Libre](https://github.com/fontef/frankruhllibre) (bundled Hebrew UI font, SIL OFL)
- [SIL Open Font License](https://openfontlicense.org/)
