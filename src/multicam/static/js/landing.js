// Landing page: poll the server for the connected cameras, twice a second is plenty.
async function refresh() {
  try {
    const res = await fetch("/api/cameras");
    const data = await res.json();
    const list = document.getElementById("camera-list");
    if (!data.cameras.length) {
      list.innerHTML = "<li>No cameras yet — open /camera on a phone.</li>";
      return;
    }
    list.innerHTML = data.cameras.map(function (c) {
      return "<li>" + escapeHtml(c.name) + (c.recording ? " — ● recording" : "") + "</li>";
    }).join("");
  } catch (e) {
    // Server hiccup: leave the old list up, try again next poll.
  }
}
function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, function (ch) {
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[ch];
  });
}
refresh();
setInterval(refresh, 2000);
