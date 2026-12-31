# Third-party components

Ha'azinu itself is MIT-licensed (see `/LICENSE`).

Other projects used at runtime:

| Component | Role | License (summary) |
|-----------|------|-------------------|
| librosa 1.0.0 | Load audio, pYIN pitch tracking, DTW alignment with a Sakoe–Chiba band | ISC |
| NumPy 2.5.3 | Array math on recordings and trop lines | BSD-3-Clause |
| sounddevice 0.5.6 | Record and play audio | MIT |
| SoundFile 0.14.0 | Save normalized teacher WAV files | BSD 3-Clause |
| Pillow 13.0.0 | Logo image loading and scaling | MIT-CMU |
| FFmpeg | Convert teacher audio → WAV (separate program on PATH or in `bin/`) | LGPLv2.1+ — see [FFmpeg legal](https://ffmpeg.org/legal.html) |
| Frank Ruhl Libre | Hebrew UI font | SIL Open Font License |
