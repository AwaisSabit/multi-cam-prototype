"""The three pages and the small HTTP APIs the phones use."""

import time


def test_landing_page_loads(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Multicam Studio" in res.data
    assert b"/qr.png" in res.data
    assert b"/camera" in res.data
    assert b"/director" in res.data


def test_camera_page_loads(client):
    res = client.get("/camera")
    assert res.status_code == 200
    assert b"Camera" in res.data
    assert b"camera.js" in res.data
    assert b"preview" in res.data


def test_director_page_loads(client):
    res = client.get("/director")
    assert res.status_code == 200
    assert b"Director" in res.data
    assert b"director.js" in res.data
    assert b"record-all" in res.data


def test_time_api_returns_server_clock(client):
    before = int(time.time() * 1000)
    res = client.get("/api/time")
    after = int(time.time() * 1000)
    assert res.status_code == 200
    server_ms = res.get_json()["server_time_ms"]
    assert before <= server_ms <= after


def test_cameras_api_empty_at_start(client):
    res = client.get("/api/cameras")
    assert res.status_code == 200
    assert res.get_json() == {"cameras": []}


def test_qr_code_is_a_png(client):
    res = client.get("/qr.png")
    assert res.status_code == 200
    assert res.content_type == "image/png"
    assert res.data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(res.data) > 200


def test_javascript_files_serve(client):
    for name in ("camera.js", "director.js", "landing.js", "socket.io.min.js"):
        res = client.get(f"/static/js/{name}")
        assert res.status_code == 200, name
        assert len(res.data) > 100


def test_unknown_page_is_404(client):
    assert client.get("/no-such-page").status_code == 404


def test_pages_advertise_https_join_url(client):
    res = client.get("/")
    assert b"https://" in res.data
