"""Generate (or re-generate) the self-signed HTTPS certificate.

Run:  python scripts/make_cert.py

The certificate covers localhost, 127.0.0.1 and this machine's LAN
address, and is valid for one year. The files land in certs/ and are
never committed. Run this again if the PC's WiFi address changes and
phones complain about the certificate.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from multicam.certs import ensure_cert
from multicam.helpers import get_join_url

if __name__ == "__main__":
    cert, key = ensure_cert()
    print(f"Certificate: {cert}")
    print(f"Private key: {key}")
    print(f"Join URL:    {get_join_url()}")
    print("Phones tap through the certificate warning once, then the camera works.")
