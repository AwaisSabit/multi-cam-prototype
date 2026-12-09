// Camera page: join the studio, open the back camera, show the preview,
// and stream a small preview to each director over WebRTC.

let socket = null;
let localStream = null;
let videoTrack = null;
let cameraName = "";
let joined = false;
let pcs = {}; // director id -> RTCPeerConnection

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

function setStatus(text) {
  statusEl.textContent = text;
}

joinBtn.addEventListener("click", async () => {
  if (joined) return;
  cameraName = nameInput.value.trim() || "Camera";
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
  socket.on("disconnect", () => setStatus("Lost connection to the studio — check WiFi."));

  // A director arrived: open a peer connection and send them our preview.
  socket.on("director_joined", (msg) => startStreamTo(msg.director_id));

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
  setStatus("Recording… (local recording starts in the next step)");
}

function stopRecording() {
  setStatus("Joined as “" + cameraName + "”. Ready.");
}

function setFlash(on) {
  setStatus("Flash " + (on ? "on" : "off") + " requested (flash control comes next).");
}

function doClap() {
  setStatus("Clap cue received (screen flash comes next).");
}
