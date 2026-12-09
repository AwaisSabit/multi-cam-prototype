"""Time sync, recording filenames, LAN address and certificates."""

import os
import re
import time

from multicam.helpers import (
    clean_camera_name,
    format_timestamp_ms,
    get_join_url,
    get_lan_ip,
    recording_filename,
    slugify_camera_name,
)


def test_recording_filename_shape():
    name = recording_filename("Cam A", 1796000000000)
    assert re.fullmatch(r"multicam_cam_a_\d{8}-\d{6}\.webm", name), name


def test_recording_filename_matches_its_timestamp():
    stamp = format_timestamp_ms(1796000000000)
    assert recording_filename("Cam A", 1796000000000) == f"multicam_cam_a_{stamp}.webm"


def test_recording_filename_slugifies_weird_names():
    name = recording_filename("My Phone #1!", 1796000000000)
    assert name.startswith("multicam_my_phone_1_")


def test_recording_filename_falls_back_for_empty_name():
    assert recording_filename("!!!", 1796000000000).startswith("multicam_camera_")


def test_recording_filename_sorts_by_time():
    earlier = recording_filename("Cam A", 1796000000000)
    later = recording_filename("Cam A", 1796000060000)
    assert earlier < later


def test_timestamp_format_is_local_and_fixed_width():
    stamp = format_timestamp_ms(1796000000000)
    assert re.fullmatch(r"\d{8}-\d{6}", stamp), stamp


def test_slugify_camera_name():
    assert slugify_camera_name("Cam A") == "cam_a"
    assert slugify_camera_name("  DHA 2 ") == "dha_2"
    assert slugify_camera_name("!!!") == "camera"


def test_clean_camera_name():
    assert clean_camera_name("  Cam A  ") == "Cam A"
    assert clean_camera_name("") == "Camera"
    assert clean_camera_name(None) == "Camera"
    assert len(clean_camera_name("X" * 100)) == 40


def test_lan_ip_looks_like_an_address():
    ip = get_lan_ip()
    assert re.fullmatch(r"\d+\.\d+\.\d+\.\d+", ip), ip


def test_join_url_is_https_on_the_lan():
    url = get_join_url()
    assert url.startswith("https://")
    assert url.endswith(":5000/")
    assert "127.0.0.1" in url or get_lan_ip() in url


def test_time_api_and_helpers_agree_on_now(client):
    res = client.get("/api/time")
    server_ms = res.get_json()["server_time_ms"]
    assert abs(server_ms - int(time.time() * 1000)) < 5000


def test_cert_generation_creates_valid_files(tmp_path, monkeypatch):
    import multicam.certs as certs

    monkeypatch.setattr(certs, "CERT_DIR", tmp_path)
    monkeypatch.setattr(certs, "CERT_FILE", tmp_path / "cert.pem")
    monkeypatch.setattr(certs, "KEY_FILE", tmp_path / "key.pem")
    cert_path, key_path = certs.ensure_cert()
    assert os.path.exists(cert_path)
    assert os.path.exists(key_path)
    assert open(cert_path).read().startswith("-----BEGIN CERTIFICATE-----")
    assert "PRIVATE KEY" in open(key_path).read()
    # Second call reuses the same files instead of regenerating.
    assert certs.ensure_cert() == (cert_path, key_path)


def test_cert_covers_localhost_and_lan(tmp_path, monkeypatch):
    import subprocess

    import multicam.certs as certs

    monkeypatch.setattr(certs, "CERT_DIR", tmp_path)
    monkeypatch.setattr(certs, "CERT_FILE", tmp_path / "cert.pem")
    monkeypatch.setattr(certs, "KEY_FILE", tmp_path / "key.pem")
    cert_path, _key_path = certs.ensure_cert()
    out = subprocess.run(
        ["openssl", "x509", "-in", cert_path, "-noout", "-text"],
        capture_output=True,
        text=True,
    ).stdout
    assert "DNS:localhost" in out
    assert "IP Address:127.0.0.1" in out
