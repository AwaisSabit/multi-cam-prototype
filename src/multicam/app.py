"""The multi-cam studio server.

One Flask + SocketIO server on the local WiFi. It serves three pages
(landing, camera, director), relays WebRTC signalling between phones, and
relays control messages from the director to the cameras. Video itself
travels phone to phone over WebRTC; the server never sees a video frame.
"""

import io
import time

import qrcode
from flask import Flask, jsonify, render_template, request, send_file
from flask_socketio import SocketIO, emit, join_room

from .helpers import clean_camera_name, get_join_url, get_lan_ip

CONTROL_COMMANDS = {"start_recording", "stop_recording", "flash_on", "flash_off", "clap"}


class StudioState:
    """Who is connected right now. Kept in memory only, no database."""

    def __init__(self):
        self.cameras = {}  # sid -> {"name": str, "recording": bool}
        self.directors = set()  # sids

    def camera_list(self):
        return [
            {"camera_id": sid, "name": info["name"], "recording": info["recording"]}
            for sid, info in self.cameras.items()
        ]


def create_app():
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["SECRET_KEY"] = "multicam-prototype-local-only"
    state = StudioState()
    app.extensions["multicam_state"] = state
    socketio = SocketIO(app, async_mode="threading", cors_allowed_origins="*")

    @app.route("/")
    def index():
        return render_template("index.html", join_url=get_join_url())

    @app.route("/camera")
    def camera_page():
        return render_template("camera.html")

    @app.route("/director")
    def director_page():
        return render_template("director.html")

    @app.route("/api/time")
    def api_time():
        """Server clock in milliseconds, for phones to sync against."""
        return jsonify({"server_time_ms": int(time.time() * 1000)})

    @app.route("/api/cameras")
    def api_cameras():
        return jsonify({"cameras": state.camera_list()})

    @app.route("/qr.png")
    def qr_png():
        """QR code of the join URL, so phones can scan instead of typing."""
        img = qrcode.make(get_join_url())
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")

    @socketio.on("connect")
    def on_connect():
        pass

    @socketio.on("register_camera")
    def on_register_camera(data):
        name = clean_camera_name((data or {}).get("name"))
        state.cameras[request.sid] = {"name": name, "recording": False}
        join_room("cameras")
        # Tell every director a camera arrived.
        socketio.emit("camera_list", {"cameras": state.camera_list()}, to="directors")
        # Tell this camera about directors already here, so it can start
        # a WebRTC connection to each of them.
        for director_sid in list(state.directors):
            emit("director_joined", {"director_id": director_sid}, to=request.sid)
        return {"camera_id": request.sid, "name": name}

    @socketio.on("register_director")
    def on_register_director():
        state.directors.add(request.sid)
        join_room("directors")
        emit("camera_list", {"cameras": state.camera_list()}, to=request.sid)
        # Tell every camera a director arrived, so cameras start streaming.
        socketio.emit("director_joined", {"director_id": request.sid}, to="cameras")
        return {"ok": True}

    @socketio.on("signal")
    def on_signal(data):
        """Relay one WebRTC signalling message (offer, answer, ICE) to its target."""
        data = data or {}
        target = data.get("to")
        payload = data.get("data")
        if not target or payload is None:
            emit("signal_error", {"message": "A signal needs a target and data."})
            return
        if target not in state.cameras and target not in state.directors:
            emit("signal_error", {"message": "That phone is not connected any more."})
            return
        emit("signal", {"from": request.sid, "data": payload}, to=target)

    @socketio.on("control")
    def on_control(data):
        """Relay one director command to one camera or to all cameras."""
        data = data or {}
        command = data.get("command")
        target = data.get("target", "all")
        if command not in CONTROL_COMMANDS:
            emit("control_error", {"message": f"Unknown command: {command}"})
            return
        if target == "all":
            socketio.emit("control", {"command": command}, to="cameras")
        elif target in state.cameras:
            emit("control", {"command": command}, to=target)
        else:
            emit("control_error", {"message": "That camera is not connected any more."})

    @socketio.on("camera_status")
    def on_camera_status(data):
        """A camera reports whether it is recording; directors see it live."""
        info = state.cameras.get(request.sid)
        if info is None:
            return
        info["recording"] = bool((data or {}).get("recording", False))
        socketio.emit(
            "camera_status",
            {
                "camera_id": request.sid,
                "name": info["name"],
                "recording": info["recording"],
            },
            to="directors",
        )

    @socketio.on("disconnect")
    def on_disconnect():
        sid = request.sid
        was_camera = state.cameras.pop(sid, None) is not None
        was_director = sid in state.directors
        state.directors.discard(sid)
        if was_camera:
            socketio.emit("camera_left", {"camera_id": sid}, to="directors")
            socketio.emit("camera_list", {"cameras": state.camera_list()}, to="directors")
        if was_director:
            socketio.emit("director_left", {"director_id": sid}, to="cameras")

    return app, socketio
