// Camera page: join the studio, open the back camera, show the preview.
// Streaming to the director and recording come in later steps.

let socket = null;
let localStream = null;
let videoTrack = null;
let cameraName = "";
let joined = false;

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
});
