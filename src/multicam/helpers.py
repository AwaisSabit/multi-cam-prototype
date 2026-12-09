"""Small helpers for the multi-cam studio: LAN address, clock, filenames."""

import re
import socket
from datetime import datetime

DEFAULT_PORT = 5000


def get_lan_ip():
    """Best guess at this machine's address on the local WiFi.

    Opens a UDP socket to a public address without sending anything;
    the socket's own address is the LAN address other devices reach us on.
    Falls back to localhost if there is no network at all.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def get_join_url(port=DEFAULT_PORT):
    """The HTTPS address phones open to join the studio."""
    return f"https://{get_lan_ip()}:{port}/"


def slugify_camera_name(name):
    """Turn a camera name into a safe piece of a filename."""
    slug = re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")
    return slug or "camera"


def clean_camera_name(name):
    """Tidy a camera name from a phone: strip it, cap it, fall back to Camera."""
    cleaned = str(name or "").strip()[:40]
    return cleaned or "Camera"


def format_timestamp_ms(synced_ms):
    """A synced epoch-millisecond value as YYYYMMDD-HHMMSS local time."""
    return datetime.fromtimestamp(synced_ms / 1000).strftime("%Y%m%d-%H%M%S")


def recording_filename(camera_name, synced_ms):
    """Filename for a clip recorded on a phone, stamped with synced time.

    Example: multicam_cam_a_20261209-201530.webm
    """
    slug = slugify_camera_name(camera_name)
    return f"multicam_{slug}_{format_timestamp_ms(synced_ms)}.webm"
