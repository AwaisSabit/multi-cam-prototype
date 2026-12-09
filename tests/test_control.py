"""Director commands reaching the cameras."""

COMMANDS = ["start_recording", "stop_recording", "flash_on", "flash_off", "clap"]


def _studio_with_two_cameras(socketio_client):
    cam1 = socketio_client()
    ack1 = cam1.emit("register_camera", {"name": "Cam A"}, callback=True)
    cam2 = socketio_client()
    ack2 = cam2.emit("register_camera", {"name": "Cam B"}, callback=True)
    director = socketio_client()
    director.emit("register_director", callback=True)
    cam1.get_received()
    cam2.get_received()
    director.get_received()
    return cam1, cam2, director, ack1["camera_id"], ack2["camera_id"]


def test_record_all_reaches_every_camera(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    director.emit("control", {"command": "start_recording", "target": "all"})
    for cam in (cam1, cam2):
        controls = [m for m in cam.get_received() if m["name"] == "control"]
        assert len(controls) == 1
        assert controls[0]["args"][0]["command"] == "start_recording"


def test_every_control_command_broadcasts(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    for command in COMMANDS:
        cam1.get_received()
        director.emit("control", {"command": command, "target": "all"})
        controls = [m for m in cam1.get_received() if m["name"] == "control"]
        assert len(controls) == 1, command
        assert controls[0]["args"][0]["command"] == command


def test_stop_all_after_record_all(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    director.emit("control", {"command": "start_recording", "target": "all"})
    director.emit("control", {"command": "stop_recording", "target": "all"})
    controls = [m for m in cam1.get_received() if m["name"] == "control"]
    assert [c["args"][0]["command"] for c in controls] == ["start_recording", "stop_recording"]


def test_control_to_one_camera_only(socketio_client):
    cam1, cam2, director, id1, id2 = _studio_with_two_cameras(socketio_client)
    director.emit("control", {"command": "flash_on", "target": id1})
    assert [m for m in cam1.get_received() if m["name"] == "control"]
    assert not [m for m in cam2.get_received() if m["name"] == "control"]


def test_control_to_unknown_camera_reports_an_error(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    director.get_received()
    director.emit("control", {"command": "flash_on", "target": "no-such-camera"})
    received = director.get_received()
    errors = [m for m in received if m["name"] == "control_error"]
    assert errors
    assert "not connected" in errors[0]["args"][0]["message"]


def test_unknown_command_is_rejected(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    director.get_received()
    director.emit("control", {"command": "explode", "target": "all"})
    received = director.get_received()
    errors = [m for m in received if m["name"] == "control_error"]
    assert errors
    assert "Unknown command" in errors[0]["args"][0]["message"]
    assert not [m for m in cam1.get_received() if m["name"] == "control"]


def test_control_does_not_reach_directors(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    other_director = socketio_client()
    other_director.emit("register_director", callback=True)
    other_director.get_received()
    director.emit("control", {"command": "clap", "target": "all"})
    assert not [m for m in other_director.get_received() if m["name"] == "control"]


def test_camera_status_reaches_the_director(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    director.get_received()
    cam1.emit("camera_status", {"recording": True})
    received = director.get_received()
    statuses = [m for m in received if m["name"] == "camera_status"]
    assert len(statuses) == 1
    assert statuses[0]["args"][0]["recording"] is True
    assert statuses[0]["args"][0]["name"] == "Cam A"


def test_camera_status_stop_reaches_the_director(socketio_client):
    cam1, cam2, director, _id1, _id2 = _studio_with_two_cameras(socketio_client)
    cam1.emit("camera_status", {"recording": True})
    cam1.emit("camera_status", {"recording": False})
    statuses = [m for m in director.get_received() if m["name"] == "camera_status"]
    assert statuses[-1]["args"][0]["recording"] is False
