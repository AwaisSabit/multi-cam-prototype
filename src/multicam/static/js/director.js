// Director page: see every camera live, tap one to make it the program view.

let socket = null;
let pcs = {}; // camera id -> RTCPeerConnection
let streams = {}; // camera id -> MediaStream
let names = {}; // camera id -> camera name
let recording = {}; // camera id -> bool
let programId = null;

const RTC_CONFIG = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };
const gridEl = document.getElementById("grid");
const programEl = document.getElementById("program");
const programNameEl = document.getElementById("program-name");
const statusEl = document.getElementById("director-status");

socket = io();
socket.on("connect", () => {
  statusEl.textContent = "Connected — waiting for cameras…";
  socket.emit("register_director", (ack) => {
    if (ack && ack.ok) statusEl.textContent = "Directing. Cameras appear below as they join.";
  });
});
socket.on("disconnect", () => { statusEl.textContent = "Lost connection to the studio — check WiFi."; });

socket.on("camera_list", (msg) => {
  const live = {};
  (msg.cameras || []).forEach((cam) => {
    live[cam.camera_id] = true;
    names[cam.camera_id] = cam.name;
    recording[cam.camera_id] = cam.recording;
    if (!pcs[cam.camera_id]) createPeerConnection(cam.camera_id);
    updateCard(cam.camera_id);
  });
  // Cameras that left: close their connection and drop their card.
  Object.keys(pcs).forEach((id) => {
    if (!live[id]) removeCamera(id);
  });
});

socket.on("camera_left", (msg) => removeCamera(msg.camera_id));

socket.on("camera_status", (msg) => {
  recording[msg.camera_id] = msg.recording;
  updateCard(msg.camera_id);
});

socket.on("signal", async (msg) => {
  const pc = pcs[msg.from];
  if (!pc) return;
  const data = msg.data || {};
  try {
    if (data.type === "offer") {
      await pc.setRemoteDescription(new RTCSessionDescription(data.sdp));
      const answer = await pc.createAnswer();
      await pc.setLocalDescription(answer);
      socket.emit("signal", { to: msg.from, data: { type: "answer", sdp: pc.localDescription } });
    } else if (data.candidate) {
      await pc.addIceCandidate(new RTCIceCandidate(data.candidate));
    }
  } catch (err) {
    console.warn("Signal failed:", err);
  }
});

function createPeerConnection(cameraId) {
  const pc = new RTCPeerConnection(RTC_CONFIG);
  pcs[cameraId] = pc;
  pc.ontrack = (event) => {
    streams[cameraId] = event.streams[0];
    const video = document.querySelector('#card-' + cssId(cameraId) + ' video');
    if (video) video.srcObject = event.streams[0];
    if (!programId) setProgram(cameraId);
  };
  pc.onicecandidate = (event) => {
    if (event.candidate) {
      socket.emit("signal", { to: cameraId, data: { candidate: event.candidate } });
    }
  };
  ensureCard(cameraId);
}

function cssId(id) {
  return id.replace(/[^a-zA-Z0-9_-]/g, "_");
}

function ensureCard(cameraId) {
  if (document.getElementById("card-" + cssId(cameraId))) return;
  const card = document.createElement("div");
  card.className = "card";
  card.id = "card-" + cssId(cameraId);
  card.innerHTML = '<video autoplay muted playsinline></video>' +
    '<div class="name"></div><div class="state">Connecting…</div>';
  card.addEventListener("click", () => setProgram(cameraId));
  gridEl.appendChild(card);
  updateCard(cameraId);
}

function updateCard(cameraId) {
  const card = document.getElementById("card-" + cssId(cameraId));
  if (!card) return;
  card.querySelector(".name").textContent = names[cameraId] || "Camera";
  const state = card.querySelector(".state");
  if (recording[cameraId]) {
    state.textContent = "● Recording";
    state.className = "state rec";
  } else if (streams[cameraId]) {
    state.textContent = "Live preview";
    state.className = "state";
  } else {
    state.textContent = "Connecting…";
    state.className = "state";
  }
  card.classList.toggle("live", programId === cameraId);
  updateRecCount();
}

function updateRecCount() {
  const ids = Object.keys(recording);
  const count = ids.filter((id) => recording[id]).length;
  const el = document.getElementById("rec-count");
  el.textContent = ids.length ? "● " + count + " of " + ids.length + " recording" : "";
  el.style.color = count ? "#f66" : "#aaa";
  el.style.fontWeight = count ? "bold" : "normal";
}

function setProgram(cameraId) {
  programId = cameraId;
  if (streams[cameraId]) programEl.srcObject = streams[cameraId];
  programNameEl.textContent = "Program: " + (names[cameraId] || "Camera");
  Object.keys(pcs).forEach((id) => updateCard(id));
}

const recordAllBtn = document.getElementById("record-all");
const stopAllBtn = document.getElementById("stop-all");
const clapBtn = document.getElementById("clap-btn");
const timerEl = document.getElementById("timer");

let recordStartedAt = null;
let timerInterval = null;

recordAllBtn.addEventListener("click", () => {
  socket.emit("control", { command: "start_recording", target: "all" });
  recordStartedAt = Date.now();
  timerEl.textContent = "00:00";
  clearInterval(timerInterval);
  timerInterval = setInterval(updateTimer, 1000);
  statusEl.textContent = "Recording on all cameras…";
});

stopAllBtn.addEventListener("click", () => {
  socket.emit("control", { command: "stop_recording", target: "all" });
  clearInterval(timerInterval);
  recordStartedAt = null;
  statusEl.textContent = "Stopped. Clips are saving on each camera phone.";
});

clapBtn.addEventListener("click", () => {
  socket.emit("control", { command: "clap", target: "all" });
  statusEl.textContent = "Clap cue sent — every camera screen flashed at once.";
});

function updateTimer() {
  if (!recordStartedAt) return;
  const seconds = Math.floor((Date.now() - recordStartedAt) / 1000);
  const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
  const ss = String(seconds % 60).padStart(2, "0");
  timerEl.textContent = mm + ":" + ss;
}

function removeCamera(cameraId) {
  if (pcs[cameraId]) { try { pcs[cameraId].close(); } catch (e) {} delete pcs[cameraId]; }
  delete streams[cameraId];
  delete names[cameraId];
  delete recording[cameraId];
  const card = document.getElementById("card-" + cssId(cameraId));
  if (card) card.remove();
  if (programId === cameraId) {
    programId = null;
    programEl.srcObject = null;
    programNameEl.textContent = "Tap a camera below to make it the program view.";
    const next = Object.keys(streams)[0];
    if (next) setProgram(next);
  }
}
