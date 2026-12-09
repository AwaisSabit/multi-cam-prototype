# Changelog

## 0.1.0 — 9 December 2026 (prototype)

First working version. Several phones on the same WiFi act as cinema
cameras; one phone directs them all.

- Flask + SocketIO server serving the landing, camera and director pages
- WebRTC preview streaming from each camera to the director (small
  preview, about 640x360 at 500 kbps)
- Director multiview grid, tap-to-switch program view, Record All,
  Stop All and a recording timer
- Local full-quality recording on each camera phone with MediaRecorder,
  saved as a downloadable file with a synced-time filename
- Flash (torch) control where the browser allows it
- Clap sync cue: all camera screens flash and beep at once
- Server clock sync so recording filenames line up across phones
- HTTPS with a self-signed certificate (camera access needs a secure
  page) and a setup script to make it
- Run script that prints the LAN address and a QR code in the terminal
- 56 tests, all passing

Not yet done: the two-phone test with real phones, a live mixed program
recording, and an installed Android app version.
