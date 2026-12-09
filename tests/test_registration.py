"""Cameras and directors registering with the studio."""

from multicam.app import create_app


def test_camera_registers_and_gets_its_name(socketio_client):
    cam = socketio_client()
    assert cam.is_connected()
    ack = cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    assert ack["name"] == "Cam A"
    assert ack["camera_id"]


def test_camera_name_is_cleaned_and_defaults(socketio_client):
    cam = socketio_client()
    ack = cam.emit("register_camera", {"name": "   "}, callback=True)
    assert ack["name"] == "Camera"
    cam2 = socketio_client()
    ack2 = cam2.emit("register_camera", {"name": "  Cam B  "}, callback=True)
    assert ack2["name"] == "Cam B"


def test_camera_name_is_capped(socketio_client):
    cam = socketio_client()
    ack = cam.emit("register_camera", {"name": "X" * 100}, callback=True)
    assert len(ack["name"]) == 40


def test_director_registers_and_sees_cameras(socketio_client, client):
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    director = socketio_client()
    ack = director.emit("register_director", callback=True)
    assert ack == {"ok": True}
    received = director.get_received()
    lists = [m for m in received if m["name"] == "camera_list"]
    assert lists
    assert lists[-1]["args"][0]["cameras"][0]["name"] == "Cam A"


def test_director_gets_updated_list_when_camera_joins(socketio_client):
    director = socketio_client()
    director.emit("register_director", callback=True)
    director.get_received()
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam B"}, callback=True)
    received = director.get_received()
    lists = [m for m in received if m["name"] == "camera_list"]
    assert lists
    assert any(c["name"] == "Cam B" for c in lists[-1]["args"][0]["cameras"])


def test_camera_learns_about_director_already_here(socketio_client):
    director = socketio_client()
    director.emit("register_director", callback=True)
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam C"}, callback=True)
    received = cam.get_received()
    joined = [m for m in received if m["name"] == "director_joined"]
    assert joined
    assert joined[0]["args"][0]["director_id"]


def test_camera_joins_first_then_director_is_announced(socketio_client):
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam D"}, callback=True)
    cam.get_received()
    director = socketio_client()
    director.emit("register_director", callback=True)
    received = cam.get_received()
    joined = [m for m in received if m["name"] == "director_joined"]
    assert joined


def test_two_cameras_both_listed(socketio_client):
    cam1 = socketio_client()
    cam1.emit("register_camera", {"name": "Cam A"}, callback=True)
    cam2 = socketio_client()
    cam2.emit("register_camera", {"name": "Cam B"}, callback=True)
    director = socketio_client()
    director.emit("register_director", callback=True)
    received = director.get_received()
    lists = [m for m in received if m["name"] == "camera_list"]
    names = {c["name"] for c in lists[-1]["args"][0]["cameras"]}
    assert names == {"Cam A", "Cam B"}


def test_state_is_fresh_per_server():
    app1, _ = create_app()
    app2, _ = create_app()
    assert app1.extensions["multicam_state"] is not app2.extensions["multicam_state"]
