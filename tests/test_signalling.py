"""WebRTC signalling relayed between a camera and a director.

The server never looks inside the messages; it just delivers each one
to the phone it is addressed to. Sids come from the protocol itself —
the camera learns the director's id from director_joined, the director
learns camera ids from camera_list — exactly like the real pages do.
"""

FAKE_OFFER = {"type": "offer", "sdp": {"type": "offer", "sdp": "v=0 fake"}}
FAKE_ANSWER = {"type": "answer", "sdp": {"type": "answer", "sdp": "v=0 fake"}}
FAKE_CANDIDATE = {"candidate": {"candidate": "candidate:1 1 udp 1 192.168.1.5 5000 typ host"}}


def _pair(socketio_client):
    """One registered camera and one registered director.

    Returns (cam, director, camera_id, director_id).
    """
    cam = socketio_client()
    cam_ack = cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    cam.get_received()
    director = socketio_client()
    director.emit("register_director", callback=True)
    joined = [m for m in cam.get_received() if m["name"] == "director_joined"]
    assert joined, "camera never heard about the director"
    director_id = joined[0]["args"][0]["director_id"]
    director.get_received()
    return cam, director, cam_ack["camera_id"], director_id


def test_offer_reaches_the_director(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    director.get_received()
    cam.emit("signal", {"to": director_id, "data": FAKE_OFFER})
    received = director.get_received()
    signals = [m for m in received if m["name"] == "signal"]
    assert len(signals) == 1
    assert signals[0]["args"][0]["from"] == cam_id
    assert signals[0]["args"][0]["data"] == FAKE_OFFER


def test_answer_reaches_the_camera(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    cam.get_received()
    director.emit("signal", {"to": cam_id, "data": FAKE_ANSWER})
    received = cam.get_received()
    signals = [m for m in received if m["name"] == "signal"]
    assert len(signals) == 1
    assert signals[0]["args"][0]["data"] == FAKE_ANSWER


def test_ice_candidate_is_relayed(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    director.get_received()
    cam.emit("signal", {"to": director_id, "data": FAKE_CANDIDATE})
    received = director.get_received()
    signals = [m for m in received if m["name"] == "signal"]
    assert signals[0]["args"][0]["data"] == FAKE_CANDIDATE


def test_signal_to_unknown_phone_reports_an_error(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    cam.get_received()
    cam.emit("signal", {"to": "no-such-phone", "data": FAKE_OFFER})
    received = cam.get_received()
    errors = [m for m in received if m["name"] == "signal_error"]
    assert errors
    assert "not connected" in errors[0]["args"][0]["message"]


def test_signal_without_target_reports_an_error(socketio_client):
    cam = socketio_client()
    cam.emit("register_camera", {"name": "Cam A"}, callback=True)
    cam.get_received()
    cam.emit("signal", {"data": FAKE_OFFER})
    received = cam.get_received()
    assert [m for m in received if m["name"] == "signal_error"]


def test_signal_without_data_reports_an_error(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    cam.get_received()
    cam.emit("signal", {"to": director_id})
    received = cam.get_received()
    assert [m for m in received if m["name"] == "signal_error"]


def test_signal_is_not_broadcast_to_other_cameras(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    other = socketio_client()
    other.emit("register_camera", {"name": "Cam B"}, callback=True)
    other.get_received()
    director.get_received()
    cam.emit("signal", {"to": director_id, "data": FAKE_OFFER})
    assert not [m for m in other.get_received() if m["name"] == "signal"]


def test_messages_go_both_ways_in_one_session(socketio_client):
    cam, director, cam_id, director_id = _pair(socketio_client)
    cam.emit("signal", {"to": director_id, "data": FAKE_OFFER})
    assert [m for m in director.get_received() if m["name"] == "signal"]
    director.emit("signal", {"to": cam_id, "data": FAKE_ANSWER})
    assert [m for m in cam.get_received() if m["name"] == "signal"]
