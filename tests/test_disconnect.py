"""What happens when a phone leaves, and what happens with bad input."""


def test_director_sees_camera_leave(socketio_client):
    cam = socketio_client()
    ack = cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    director = socketio_client()
    director.emit("register_director", callback=True)
    director.get_received()
    cam.disconnect()
    received = director.get_received()
    left = [m for m in received if m["name"] == "camera_left"]
    assert len(left) == 1
    assert left[0]["args"][0]["camera_id"] == ack["camera_id"]
    lists = [m for m in received if m["name"] == "camera_list"]
    assert lists[-1]["args"][0]["cameras"] == []


def test_camera_list_empties_after_all_cameras_leave(socketio_client, client):
    cam1 = socketio_client()
    cam1.emit("register_camera", {"name": "Cam A"}, callback=True)
    cam2 = socketio_client()
    cam2.emit("register_camera", {"name": "Cam B"}, callback=True)
    cam1.disconnect()
    cam2.disconnect()
    assert client.get("/api/cameras").get_json() == {"cameras": []}


def test_director_leaving_is_announced_to_cameras(socketio_client):
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    director = socketio_client()
    director.emit("register_director", callback=True)
    cam.get_received()
    director.disconnect()
    received = cam.get_received()
    left = [m for m in received if m["name"] == "director_left"]
    assert len(left) == 1
    assert left[0]["args"][0]["director_id"]


def test_disconnect_of_unknown_client_does_not_crash(socketio_client):
    plain = socketio_client()
    assert plain.is_connected()
    plain.disconnect()
    cam = socketio_client()
    ack = cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    assert ack["name"] == "Cam A"


def test_camera_status_from_unregistered_client_is_ignored(socketio_client):
    director = socketio_client()
    director.emit("register_director", callback=True)
    stranger = socketio_client()
    stranger.emit("camera_status", {"recording": True})
    received = director.get_received()
    assert not [m for m in received if m["name"] == "camera_status"]


def test_signal_from_unregistered_client_to_unknown_target_errors(socketio_client):
    stranger = socketio_client()
    stranger.get_received()
    stranger.emit("signal", {"to": "nobody", "data": {"type": "offer"}})
    received = stranger.get_received()
    assert [m for m in received if m["name"] == "signal_error"]


def test_control_from_camera_is_relayed_like_any_other(socketio_client):
    # The server does not check who sends a control; the pages only
    # ever send them from the director. A camera sending one reaches
    # the cameras too — documented behaviour, not a crash.
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    cam.get_received()
    cam.emit("control", {"command": "clap", "target": "all"})
    controls = [m for m in cam.get_received() if m["name"] == "control"]
    assert len(controls) == 1


def test_empty_camera_name_and_missing_fields_do_not_crash(socketio_client):
    cam = socketio_client()
    ack = cam.emit("register_camera", {}, callback=True)
    assert ack["name"] == "Camera"
    ack2 = cam.emit("register_camera", {"name": None}, callback=True)
    assert ack2["name"] == "Camera"
    cam.emit("signal", {})
    cam.emit("control", {})
    assert cam.is_connected()
