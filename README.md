# Multicam Studio — prototype

Several phones on the same WiFi become cinema cameras. One phone is the
director: it sees every camera live, switches between them, and starts
and stops recording on all of them at once.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

**Version 0.1.0 — this is a prototype.** It works, but it is the first
working version, not a finished product. The two-phone test has not been
done yet (see below).

## How the studio works

1. You run one small Python server on your PC. It is on the same WiFi as
   the phones.
2. Each camera phone opens the server address in its browser, taps
   "Join as a camera", and points its back camera at the scene.
3. The director phone opens the same address, taps "Open the director",
   and sees every camera live in a grid.
4. The director taps a camera to make it the big program view, taps
   "Record all" to start every phone recording at the same time, and
   "Stop all" to stop them.
5. Each phone records its own clip **on that phone, in full quality**.
   Only a small preview (about 640x360, 500 kbps) travels over the WiFi
   to the director — that is what makes it work on normal home WiFi.
   After the shoot, collect the clips from the phones and cut between
   the angles in an editor.

To line the angles up in editing, the director taps "Clap / sync cue":
every camera screen flashes white and beeps at the same moment, like a
clapperboard. Recording filenames also carry the studio clock
(`multicam_cam_a_20261209-201530.webm`), so clips from every phone sort
together.

## Run it (Windows)

```bat
cd multi-cam-prototype
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

On macOS/Linux the same, with `python3` and `.venv/bin/activate`.

`run.py` prints the join address and a QR code in the terminal, for
example `https://192.168.1.5:5000/`. Phones join by scanning the code or
opening the address.

## The certificate step — read this first

Phone browsers only allow camera access on a **secure** page. A plain
`http://` address on your WiFi is not secure, so the camera would be
blocked. That is why the server runs **HTTPS with a self-signed
certificate**, made on your own PC by `scripts/make_cert.py` (run
automatically the first time you start the server).

On each phone, the first time you open the address, the browser warns
that the certificate is not trusted. That is expected — you made it
yourself. Tap **Advanced → Proceed** (Chrome) or **Show Details →
visit this website** (Safari). After that one tap, the camera works.
If your PC's WiFi address changes, run `python scripts/make_cert.py`
again to make a fresh certificate.

## The two-phone test (for you to try)

I could not test this with two real phones from here — no phone and no
headless browser were available in this workspace (installing one needed
an approval that timed out). So please try it yourself, exactly like
this:

1. Connect your PC and two phones to the same WiFi.
2. On the PC: `python run.py`. Note the address and QR code.
3. Phone 1: scan the code, tap through the certificate warning, tap
   "Join as a camera", name it "Cam A", allow the camera.
4. Phone 2: scan the code, tap through the warning, tap "Open the
   director".
5. Phone 2 should show Cam A's live preview. Tap "Record all", wait
   10 seconds, tap the clap button, tap "Stop all".
6. Phone 1 should offer a download: `multicam_cam_a_<time>.webm`.
   That is your full-quality clip.

Full step-by-step notes, including what to check if something does not
work, are in [docs/USAGE.md](docs/USAGE.md).

## What the server does and does not do

- Serves three pages: landing (join URL + QR + connected cameras),
  `/camera`, `/director`.
- Relays WebRTC signalling (offers, answers, ICE) and director
  commands between phones. **Video itself travels phone to phone; the
  server never sees a frame.**
- Broadcasts its clock at `/api/time` so phones stamp filenames with
  the same time.
- Knows nothing about your footage: clips live on the phones only.

## Honest limitations

- **Previews lag a fraction of a second.** That is normal for WebRTC
  and fine for monitoring; the local recordings are not affected.
- **Phones get hot and drain battery while recording**, same as any
  camera app. Keep them charged and out of direct sun.
- **Android Chrome works best.** iPhone Safari can join, but Safari
  limits camera choice, background tabs pause the stream, and
  MediaRecorder saves in a different format. Test iPhones separately
  before relying on them.
- **One WiFi network, one room.** Phones must stay on the same WiFi
  and in range. A weak signal drops previews first; local recording
  keeps going.
- **No live switched output yet.** The director watches and records,
  but the prototype does not mix the angles into one live video file.
  You cut between angles in an editor afterwards — the normal
  cinema way.
- **The certificate warning** appears once per phone (see above).
- **The two-phone test is still to be done by you** (see above).

## What a full Android app version would add

- A real installed app instead of a browser page: no certificate
  warning, the back camera opens straight away, recording keeps going
  with the screen off.
- 4K recording, manual focus/exposure, and the torch without browser
  limits.
- Timecode embedded in every clip, so angles line up without a clap.
- A live mixed program recording on the director phone.
- Reconnection that survives a phone briefly leaving the WiFi.

## Tests

56 tests, all passing:

```bash
.venv/bin/python -m pytest -q
```

They cover the pages, camera/director registration, signalling relay,
record control broadcasts, disconnect handling, time sync, filenames
and certificate generation — using simulated SocketIO clients. Real
multi-phone WebRTC cannot be tested headlessly, which is why the
two-phone test above matters.
