FFmpeg for Learn to Lein
=======================

Place an FFmpeg executable here so the app can convert teacher audio
(MP3, M4A, etc.) to WAV:

  bin/ffmpeg.exe   (Windows)
  bin/ffmpeg       (macOS / Linux)

If this folder has no binary, the app looks for ffmpeg on the system PATH.

For release / installer builds, use an LGPL "essentials" FFmpeg (no
--enable-gpl / no libx264 when possible). Include the LGPL license text
and source (or a link to the exact source) with the installer, and mention
FFmpeg in About / notices. See https://ffmpeg.org/legal.html

Do not commit ffmpeg.exe to the repository.
