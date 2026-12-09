// Camera page: join the studio, open the back camera, show the preview,
// and stream a small preview to each director over WebRTC.

let socket = null;
let localStream = null;
let videoTrack = null;
let cameraName = "";
let joined = false;
let pcs = {}; // director id -> RTCPeerConnection
let mediaRecorder = null;
let recordChunks = [];
let recording = false;
let timeOffsetMs = 0; // server time minus this phone's time; set by time sync

// A public STUN server is only a fallback for finding our own address;
// on the same WiFi the phones reach each other directly.
const RTC_CONFIG = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };
const PREVIEW_MAX_BITRATE = 500000; // 500 kbps is plenty for a monitor preview
const PREVIEW_SCALE_DOWN = 2; // send at half the captured resolution

const statusEl = document.getElementById("status");
const previewEl = document.getElementById("preview");
const joinBtn = document.getElementById("join-btn");
const nameInput = document.getElementById("cam-name");
const recBtn = document.getElementById("rec-btn");
const flashBtn = document.getElementById("flash-btn");

// The red button also works on its own, for testing one phone alone.
recBtn.addEventListener("click", () => {
  if (recording) stopRecording();
  else startRecording();
});

function setStatus(text) {
  statusEl.textContent = text;
}

// Learn the server's clock: ask /api/time five times, take the middle
// offset. Recording filenames then use server time, so clips from
// every phone sort together and line up in editing.
async function syncTime() {
  const offsets = [];
  for (let i = 0; i < 5; i++) {
    try {
      const before = Date.now();
      const res = await fetch("/api/time");
      const data = await res.json();
      const after = Date.now();
      offsets.push(data.server_time_ms + (after - before) / 2 - after);
    } catch (e) {
      // One failed probe is fine; the others still count.
    }
  }
  if (offsets.length) {
    offsets.sort((a, b) => a - b);
    timeOffsetMs = offsets[Math.floor(offsets.length / 2)];
  }
}

joinBtn.addEventListener("click", async () => {
  if (joined) return;
  cameraName = nameInput.value.trim() || "Camera";
  setStatus("Syncing the clock with the studio…");
  await syncTime();
  setStatus("Opening the back camera…");
  try {
    localStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: true,
    });
  } catch (err) {
    setStatus("Camera blocked: " + err.name + ". Allow camera access and reload.");
    return;
  }
  videoTrack = localStream.getVideoTracks()[0];
  previewEl.srcObject = localStream;
  joinBtn.disabled = true;
  nameInput.disabled = true;

  socket = io();
  socket.on("connect", () => {
    socket.emit("register_camera", { name: cameraName }, (ack) => {
      joined = true;
      setStatus("Joined as “" + ack.name + "”. Waiting for the director…");
      recBtn.disabled = false;
      flashBtn.disabled = false;
    });
  });
  socket.on("disconnect", () => {
    setStatus("Lost connection to the studio — check WiFi.");
    Object.values(pcs).forEach((pc) => { try { pc.close(); } catch (e) {} });
    pcs = {};
  });

  // A director arrived: open a peer connection and send them our preview.
  socket.on("director_joined", (msg) => startStreamTo(msg.director_id));

  // A director left: close that peer connection so nothing streams nowhere.
  socket.on("director_left", (msg) => {
    const pc = pcs[msg.director_id];
    if (pc) {
      try { pc.close(); } catch (e) {}
      delete pcs[msg.director_id];
    }
  });

  // Commands from the director: record, stop, flash, clap.
  socket.on("control", (msg) => handleControl(msg.command));

  // Answers and ICE candidates coming back from a director.
  socket.on("signal", async (msg) => {
    const pc = pcs[msg.from];
    if (!pc) return;
    const data = msg.data || {};
    try {
      if (data.type === "answer") {
        await pc.setRemoteDescription(new RTCSessionDescription(data.sdp));
      } else if (data.candidate) {
        await pc.addIceCandidate(new RTCIceCandidate(data.candidate));
      }
    } catch (err) {
      console.warn("Signal failed:", err);
    }
  });
});

async function startStreamTo(directorId) {
  if (pcs[directorId] || !videoTrack) return;
  const pc = new RTCPeerConnection(RTC_CONFIG);
  pcs[directorId] = pc;
  // Send only video to the director (audio stays in the local recording).
  // Cap the preview bitrate and resolution: the full-quality clip is
  // recorded on this phone, the director only needs a monitor feed.
  const sender = pc.addTrack(videoTrack, localStream);
  try {
    const params = sender.getParameters();
    params.encodings = [{ maxBitrate: PREVIEW_MAX_BITRATE, scaleResolutionDownBy: PREVIEW_SCALE_DOWN }];
    await sender.setParameters(params);
  } catch (err) {
    console.warn("Could not cap preview bitrate:", err);
  }
  pc.onicecandidate = (event) => {
    if (event.candidate) {
      socket.emit("signal", { to: directorId, data: { candidate: event.candidate } });
    }
  };
  const offer = await pc.createOffer();
  await pc.setLocalDescription(offer);
  socket.emit("signal", { to: directorId, data: { type: "offer", sdp: pc.localDescription } });
}

// One entry point for every director command. The recording, flash and
// clap actions themselves live in the functions below.
function handleControl(command) {
  if (command === "start_recording") startRecording();
  else if (command === "stop_recording") stopRecording();
  else if (command === "flash_on") setFlash(true);
  else if (command === "flash_off") setFlash(false);
  else if (command === "clap") doClap();
}

function startRecording() {
  if (recording || !localStream) return;
  const mimeType = pickMimeType();
  recordChunks = [];
  try {
    mediaRecorder = new MediaRecorder(localStream, {
      mimeType: mimeType,
      videoBitsPerSecond: 8000000,
    });
  } catch (err) {
    setStatus("This browser cannot record video: " + err.message);
    return;
  }
  mediaRecorder.ondataavailable = (event) => {
    if (event.data && event.data.size) recordChunks.push(event.data);
  };
  mediaRecorder.onstop = saveRecording;
  mediaRecorder.start(1000);
  recording = true;
  recBtn.textContent = "■ Stop recording";
  document.getElementById("rec-dot").style.display = "inline";
  setStatus("● Recording locally in full quality…");
  if (socket) socket.emit("camera_status", { recording: true });
}

function stopRecording() {
  if (!recording || !mediaRecorder) return;
  mediaRecorder.stop();
  recording = false;
  recBtn.textContent = "● Start recording";
  document.getElementById("rec-dot").style.display = "none";
  setStatus("Saving the clip on this phone…");
  if (socket) socket.emit("camera_status", { recording: false });
}

// Called when the recorder stops: turn the chunks into a file the
// user can save on this phone. The filename carries the synced time,
// so clips from every phone line up in editing.
function saveRecording() {
  const type = (mediaRecorder && mediaRecorder.mimeType) || "video/webm";
  const blob = new Blob(recordChunks, { type: type });
  const url = URL.createObjectURL(blob);
  const link = document.getElementById("download-link");
  const ext = type.indexOf("mp4") !== -1 ? "mp4" : "webm";
  link.href = url;
  link.download = recordingFilename(cameraName, Date.now() + timeOffsetMs, ext);
  document.getElementById("download").style.display = "block";
  setStatus("Clip saved — tap “Download recording” to keep it on this phone.");
}

function pickMimeType() {
  const candidates = [
    "video/webm;codecs=vp9,opus",
    "video/webm;codecs=vp8,opus",
    "video/webm",
    "video/mp4",
  ];
  for (const candidate of candidates) {
    try {
      if (MediaRecorder.isTypeSupported(candidate)) return candidate;
    } catch (e) {}
  }
  return "";
}

// Same naming as the server helper: multicam_<name>_<YYYYMMDD-HHMMSS>.<ext>
function recordingFilename(name, syncedMs, ext) {
  const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "camera";
  const d = new Date(syncedMs);
  const pad = (n) => String(n).padStart(2, "0");
  const stamp = d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) +
    "-" + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds());
  return "multicam_" + slug + "_" + stamp + "." + ext;
}

let flashOn = false;

// The phone's torch, where the browser allows it (Android Chrome does;
// most other browsers refuse, and we say so instead of failing silently).
async function setFlash(on) {
  flashOn = on;
  flashBtn.textContent = "Flash: " + (on ? "on" : "off");
  if (!videoTrack) return;
  try {
    await videoTrack.applyConstraints({ advanced: [{ torch: on }] });
    setStatus("Flash " + (on ? "on" : "off") + ".");
  } catch (err) {
    setStatus("This phone's browser does not allow torch control (" + err.name + ").");
  }
}

flashBtn.addEventListener("click", () => setFlash(!flashOn));

// The clap: every camera screen flashes white and beeps at the same
// moment. In editing, line up the flash (or the beep in the audio) and
// every angle is in sync — the poor man's clapperboard.
function doClap() {
  const flash = document.getElementById("clap-flash");
  flash.style.transition = "none";
  flash.style.opacity = "1";
  requestAnimationFrame(() => {
    flash.style.transition = "opacity 0.4s";
    flash.style.opacity = "0";
  });
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.frequency.value = 1200;
    gain.gain.setValueAtTime(0.3, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.15);
    osc.connect(gain).connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.15);
  } catch (e) {
    // No audio, the white flash alone still marks the sync point.
  }
  setStatus("👏 Clap cue — flash marked in your recording.");
}
