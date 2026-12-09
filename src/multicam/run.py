"""Start the multi-cam studio server (HTTPS, on the local WiFi)."""

import qrcode

from .app import create_app
from .certs import ensure_cert
from .helpers import DEFAULT_PORT, get_join_url


def main():
    cert, key = ensure_cert()
    join_url = get_join_url(DEFAULT_PORT)
    print()
    print("  🎬  Multicam Studio 0.1.0 — prototype")
    print()
    print(f"  Open on every phone:  {join_url}")
    print("  (Tap through the certificate warning once: Advanced -> Proceed.)")
    print()
    print("  Or scan this code with a phone camera:")
    print()
    qr = qrcode.QRCode(border=1)
    qr.add_data(join_url)
    qr.print_ascii(invert=True)
    print()
    print("  Camera phones: open the link, tap “Join as a camera”.")
    print("  Director phone: open the link, tap “Open the director”.")
    print("  Press Ctrl+C to stop.")
    print()
    app, socketio = create_app()
    socketio.run(
        app,
        host="0.0.0.0",
        port=DEFAULT_PORT,
        ssl_context=(cert, key),
        allow_unsafe_werkzeug=True,
    )


if __name__ == "__main__":
    main()
