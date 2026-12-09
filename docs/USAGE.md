# Usage guide — the two-phone test

This is the first real test of the studio. It takes about five minutes
and two phones (plus your PC). Do it once with two phones before adding
a third or fourth.

## Before you start

- Your PC and both phones are on the **same WiFi**.
- The phones are charged (recording drains battery fast).
- Use Android phones with Chrome for the first test — it is the
  best-supported combination.

## Steps

1. On your PC, in the project folder:
   ```bat
   .venv\Scripts\activate
   python run.py
   ```
   The terminal prints an address like `https://192.168.1.5:5000/` and a
   QR code. Keep this window open — closing it stops the studio.
2. **Phone 1 (camera):** open the phone camera, scan the QR code, and
   open the link. Chrome warns about the certificate — tap **Advanced →
   Proceed to 192.168.1.5 (unsafe)**. This is your own server; the
   warning appears because the certificate is self-signed.
3. On the landing page tap **Join as a camera**. Type a name, e.g.
   "Cam A", and tap **Join studio**. Allow the camera and microphone
   when asked. You should see your own back camera on the screen, and
   the status should say you joined.
4. **Phone 2 (director):** scan the same QR code, tap through the same
   certificate warning, and tap **Open the director**.
5. Phone 2 should show Cam A's live preview in the grid within a few
   seconds. Tap the preview once — it becomes the big program view.
6. Point Phone 1 at something and tap **Record all** on Phone 2. The
   timer runs and Phone 1 shows a red REC dot. Record for 10 seconds.
7. Tap **Clap / sync cue** on Phone 2. Both phones flash white and
   beep — that flash is the mark you line up in editing.
8. Tap **Stop all**. On Phone 1 a download link appears:
   `multicam_cam_a_<date>-<time>.webm`. Tap it to save the clip on
   that phone. That file is the full-quality recording.
9. Play the clip on Phone 1. It should be smooth and in sync with what
   you filmed.

## Adding more cameras

Repeat steps 2–3 on each extra phone with a different name ("Cam B",
"Cam C"). They appear in the director's grid automatically. There is
no fixed limit, but on home WiFi three or four cameras is a sensible
first shoot — each one adds a preview stream.

## If something does not work

- **"Camera blocked" on the camera phone:** you opened the page over
  `http://` instead of `https://`, or you refused the camera
  permission. Close the tab, open the `https://` address again, and
  allow the camera.
- **Certificate warning loop:** the PC's WiFi address changed since
  the certificate was made. On the PC run `python scripts/make_cert.py`
  and try again.
- **Director sees no cameras:** the phones are not on the same WiFi,
  or the camera phone has not tapped "Join studio" yet. Check the
  landing page's "Connected cameras" list on the PC.
- **Preview is black but the camera joined:** wait 5 seconds — WebRTC
  takes a moment to connect. If it stays black, reload the director
  page. Both phones must have a strong WiFi signal.
- **Preview freezes:** the WiFi is struggling. Move closer to the
  router. The local recording on the camera phone is not affected.
- **No download link after stopping:** the recording may have failed
  to start (some browsers block it). Check the status line on the
  camera phone, and try the red record button on that phone alone.
- **iPhone Safari:** the camera opens, but Safari may pause the stream
  if you switch apps, and the torch control usually does not work.
  Treat iPhones as extra angles, not the main one, until tested.

## After the shoot

Collect the `.webm` clips from the phones (USB cable or any file
transfer). In your editor, put all angles on the timeline, line up the
white flash from the clap cue (or the beep in the audio), and cut
between angles. Filenames carry the studio clock, so clips recorded at
the same time sort next to each other.
